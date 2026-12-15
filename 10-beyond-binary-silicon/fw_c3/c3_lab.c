/* Bare-metal ESP32-C3 (RV32I @ 160 MHz) RAM-only physics & noise computing firmware.
 * Zero OS, zero SDK, zero flash writes. Loaded directly into SRAM1 via ROM load_ram.
 */
#include <stdint.h>
#include <stddef.h>
#include "ising_instance.h"

#define REG(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

/* ESP32-C3 hardware MMIO bases */
#define RTC_CNTL_BASE   0x60008000u
#define TIMG0_BASE      0x6001F000u
#define TIMG1_BASE      0x60020000u
#define RNG_DATA_REG    0x600260B0u
#define APB_SARADC_BASE 0x60040000u
#define USB_JTAG_BASE   0x60043000u
#define SYSTEM_BASE     0x600C0000u

/* ROM function: internal analog I2C register masked write (esp32c3.rom.ld) */
typedef void (*rom_i2c_writeReg_Mask_t)(
    uint8_t block, uint8_t host_id, uint8_t reg_add,
    uint8_t msb, uint8_t lsb, uint8_t indata
);
static const rom_i2c_writeReg_Mask_t rom_i2c_writeReg_Mask =
    (rom_i2c_writeReg_Mask_t)0x40001960u;

/* ESP32-C3 machine performance counter (cycle counter) CSRs */
static inline uint32_t rd_mpccr(void) {
    uint32_t v;
    __asm__ volatile ("csrr %0, 0x7e2" : "=r"(v));
    return v;
}

static inline void delay_cycles(uint32_t cyc) {
    if (cyc == 0) return;
    uint32_t start = rd_mpccr();
    while ((uint32_t)(rd_mpccr() - start) < cyc) {}
}

/* Native USB-Serial-JTAG polling I/O (EP1 = +0x00, EP1_CONF = +0x04) */
static uint8_t usb_rx_u8(void) {
    while ((REG(USB_JTAG_BASE + 0x04u) & 4u) == 0u) {}
    return (uint8_t)(REG(USB_JTAG_BASE + 0x00u) & 0xFFu);
}

static uint16_t usb_rx_u16(void) {
    uint16_t lo = usb_rx_u8();
    uint16_t hi = usb_rx_u8();
    return (uint16_t)(lo | (hi << 8));
}

static uint32_t usb_rx_u32(void) {
    uint32_t b0 = usb_rx_u8();
    uint32_t b1 = usb_rx_u8();
    uint32_t b2 = usb_rx_u8();
    uint32_t b3 = usb_rx_u8();
    return b0 | (b1 << 8) | (b2 << 16) | (b3 << 24);
}

static inline void usb_tx_flush(void) {
    REG(USB_JTAG_BASE + 0x04u) = 1u; /* WR_DONE */
}

static inline void usb_tx_u8_raw(uint8_t b) {
    while ((REG(USB_JTAG_BASE + 0x04u) & 2u) == 0u) {}
    REG(USB_JTAG_BASE + 0x00u) = (uint32_t)b;
}

static void usb_tx_bytes(const uint8_t *buf, uint32_t len) {
    uint32_t in_pkt = 0;
    for (uint32_t i = 0; i < len; ++i) {
        usb_tx_u8_raw(buf[i]);
        in_pkt++;
        if (in_pkt == 64u) {
            /* 64-byte full USB FS packet auto-commits; reset counter */
            in_pkt = 0;
        }
    }
    if (in_pkt != 0u || len == 0u) {
        usb_tx_flush();
    }
}

static void usb_tx_u32_buf(const uint32_t *words, uint32_t n_words) {
    usb_tx_bytes((const uint8_t *)words, n_words * 4u);
}

static void usb_tx_pulse(uint8_t marker) {
    usb_tx_u8_raw(marker);
    usb_tx_flush();
}

/* Disable all watchdogs and switch CPU to 160 MHz PLL */
static void hw_init(void) {
    /* RTC WDT */
    REG(RTC_CNTL_BASE + 0xA8u) = 0x50D83AA1u;
    REG(RTC_CNTL_BASE + 0x90u) = 0u;
    REG(RTC_CNTL_BASE + 0xA8u) = 0u;
    /* Super WDT */
    REG(RTC_CNTL_BASE + 0xB0u) = 0x8F1D312Au;
    REG(RTC_CNTL_BASE + 0xACu) = 0xC0000000u;
    REG(RTC_CNTL_BASE + 0xB0u) = 0u;
    /* TIMG0 & TIMG1 WDT */
    REG(TIMG0_BASE + 0x64u) = 0x50D83AA1u;
    REG(TIMG0_BASE + 0x48u) = 0u;
    REG(TIMG0_BASE + 0x64u) = 0u;
    REG(TIMG1_BASE + 0x64u) = 0x50D83AA1u;
    REG(TIMG1_BASE + 0x48u) = 0u;
    REG(TIMG1_BASE + 0x64u) = 0u;

    /* Switch CPU to 160 MHz PLL (480 MHz PLL / 3) */
    uint32_t v = REG(SYSTEM_BASE + 0x08u);
    v = (v & ~7u) | 5u;
    REG(SYSTEM_BASE + 0x08u) = v;

    v = REG(SYSTEM_BASE + 0x58u);
    v = (v & ~0xC00u) | 0x400u;
    REG(SYSTEM_BASE + 0x58u) = v;

    /* Enable machine cycle counter CSR 0x7E2 */
    __asm__ volatile ("csrw 0x7e0, %0" :: "r"(1u));
    __asm__ volatile ("csrw 0x7e1, %0" :: "r"(1u));

    /* Configure TIMG0 T0 as free-running 40 MHz XTAL counter (divider = 2 -> 20 MHz) */
    REG(SYSTEM_BASE + 0x10u) |= (1u << 13); /* TIMERGROUP_CLK_EN */
    REG(TIMG0_BASE + 0x00u) = 0u;
    REG(TIMG0_BASE + 0x18u) = 0u; /* load lo */
    REG(TIMG0_BASE + 0x1Cu) = 0u; /* load hi */
    REG(TIMG0_BASE + 0x20u) = 1u; /* trigger load */
    /* EN=1 (bit31), INCREASE=1 (bit30), DIVIDER=2 (bits28:13), USE_XTAL=1 (bit9) */
    REG(TIMG0_BASE + 0x00u) = (1u << 31) | (1u << 30) | (2u << 13) | (1u << 9);
}

static inline uint32_t rd_timg0_lo(void) {
    REG(TIMG0_BASE + 0x0Cu) = (1u << 31); /* T0UPDATE = BIT(31) */
    while (REG(TIMG0_BASE + 0x0Cu) & (1u << 31)) {}
    return REG(TIMG0_BASE + 0x04u);
}

/* --- Physical Entropy Source Control (Espressif bootloader_random_esp32c3) --- */
static void set_field(uint32_t addr, uint32_t shift, uint32_t mask, uint32_t val) {
    uint32_t r = REG(addr);
    r = (r & ~(mask << shift)) | ((val & mask) << shift);
    REG(addr) = r;
}

static void sar_entropy_off(void) {
    rom_i2c_writeReg_Mask(0x69u, 0u, 7u, 6u, 6u, 0u);
    REG(APB_SARADC_BASE + 0x04u) &= ~(1u << 24); /* TIMER_EN = 0 */
    REG(APB_SARADC_BASE + 0x50u) &= ~(1u << 31); /* APB_ADC_TRANS = 0 */
    set_field(APB_SARADC_BASE + 0x18u, 0u, 0xFFFFFFu, 0xFFFFFFu);
    set_field(APB_SARADC_BASE + 0x1Cu, 0u, 0xFFFFFFu, 0xFFFFFFu);
    REG(APB_SARADC_BASE + 0x54u) &= ~(1u << 20); /* CLK_EN = 0 */
    set_field(APB_SARADC_BASE + 0x00u, 27u, 0x3u, 0u); /* XPD_SAR_FORCE = 0 */
    set_field(RTC_CNTL_BASE + 0x11Cu, 30u, 0x3u, 0u);  /* FORCE_XPD_SAR = 0 */
    /* Disable digital RC_FAST_CLK (CLK8M) feed to RNG */
    REG(RTC_CNTL_BASE + 0x70u) &= ~(1u << 10);
    delay_cycles(800000u); /* 5 ms settle */
}

static void all_entropy_off(void) {
    sar_entropy_off();
    /* Also power down asynchronous RC_FAST_CLK (CK8M) while keeping XTAL active */
    uint32_t r = REG(RTC_CNTL_BASE + 0x70u);
    r &= ~((1u << 10) | (1u << 9)); /* DIG_CLK8M_EN=0, DIG_CLK8M_D256_EN=0 */
    r |= (1u << 6) | (1u << 25);    /* ENB_CK8M=1, CK8M_FORCE_PD=1 */
    REG(RTC_CNTL_BASE + 0x70u) = r;
    delay_cycles(800000u);
}

static void sar_entropy_clk8m_only(void) {
    sar_entropy_off();
    /* Re-enable RC_FAST_CLK (CK8M) and route DIG_CLK8M_EN=1 without SAR ADC */
    uint32_t r = REG(RTC_CNTL_BASE + 0x70u);
    r &= ~((1u << 6) | (1u << 25)); /* ENB_CK8M=0, CK8M_FORCE_PD=0 */
    r |= (1u << 10) | (1u << 9);    /* DIG_CLK8M_EN=1, DIG_CLK8M_D256_EN=1 */
    REG(RTC_CNTL_BASE + 0x70u) = r;
    delay_cycles(800000u);
}

static void sar_entropy_on(void) {
    /* Re-enable RC_FAST_CLK + DIG_CLK8M_EN + full SAR ADC2 Vref continuous thermal noise */
    uint32_t r = REG(RTC_CNTL_BASE + 0x70u);
    r &= ~((1u << 6) | (1u << 25));
    r |= (1u << 10) | (1u << 9);
    REG(RTC_CNTL_BASE + 0x70u) = r;
    set_field(RTC_CNTL_BASE + 0x11Cu, 30u, 0x3u, 0x3u); /* FORCE_XPD_SAR = 3 */
    REG(RTC_CNTL_BASE + 0x34u) |= (1u << 22);           /* SAR_I2C_PU */

    rom_i2c_writeReg_Mask(0x69u, 0u, 7u, 6u, 6u, 1u);   /* SARADC2_ENCAL_REF = 1 */
    rom_i2c_writeReg_Mask(0x69u, 0u, 7u, 1u, 0u, 0u);   /* DTEST_RTC = 0 */
    rom_i2c_writeReg_Mask(0x69u, 0u, 7u, 3u, 3u, 0u);   /* ENT_RTC = 0 */
    rom_i2c_writeReg_Mask(0x69u, 0u, 7u, 2u, 2u, 0u);   /* ENT_TSENS = 0 */

    REG(SYSTEM_BASE + 0x10u) |= (1u << 28);             /* APB_SARADC_CLK_EN */
    REG(SYSTEM_BASE + 0x18u) &= ~(1u << 28);            /* APB_SARADC_RST = 0 */

    set_field(APB_SARADC_BASE + 0x54u, 21u, 0x3u, 0x2u); /* CLK_SEL = 2 */
    REG(APB_SARADC_BASE + 0x54u) |= (1u << 20);          /* CLK_EN = 1 */
    REG(APB_SARADC_BASE + 0x00u) |= (1u << 6);           /* SAR_CLK_GATED = 1 */
    set_field(APB_SARADC_BASE + 0x00u, 27u, 0x3u, 0x3u); /* XPD_SAR_FORCE = 3 */
    set_field(APB_SARADC_BASE + 0x00u, 7u, 0xFFu, 1u);   /* SAR_CLK_DIV = 1 */

    set_field(APB_SARADC_BASE + 0x0Cu, 8u, 0xFFu, 8u);   /* RSTB_WAIT = 8 */
    set_field(APB_SARADC_BASE + 0x0Cu, 0u, 0xFFu, 5u);   /* XPD_WAIT = 5 */
    set_field(APB_SARADC_BASE + 0x0Cu, 16u, 0xFFu, 100u);/* STANDBY_WAIT = 100 */

    REG(APB_SARADC_BASE + 0x00u) |= (1u << 23);          /* SAR_PATT_P_CLEAR = 1 */
    REG(APB_SARADC_BASE + 0x00u) &= ~(1u << 23);         /* SAR_PATT_P_CLEAR = 0 */
    set_field(APB_SARADC_BASE + 0x00u, 15u, 0x7u, 0u);   /* SAR_PATT_LEN = 0 */
    set_field(APB_SARADC_BASE + 0x18u, 0u, 0xFFFFFFu, 0x9CFFFFu);
    set_field(APB_SARADC_BASE + 0x1Cu, 0u, 0xFFFFFFu, 0xFFFFFFu);

    set_field(APB_SARADC_BASE + 0x04u, 12u, 0xFFFu, 100u); /* TIMER_TARGET = 100 */
    set_field(APB_SARADC_BASE + 0x54u, 0u, 0xFFu, 15u);    /* CLKM_DIV_NUM = 15 */
    REG(APB_SARADC_BASE + 0x04u) &= ~1u;                   /* MEAS_NUM_LIMIT = 0 */
    REG(APB_SARADC_BASE + 0x50u) |= (1u << 31);            /* APB_ADC_TRANS = 1 */
    REG(APB_SARADC_BASE + 0x04u) |= (1u << 24);            /* TIMER_EN = 1 */
    delay_cycles(1600000u); /* 10 ms settle */
}

/* --- Software PRNG & CRC32 --- */
static inline uint32_t xorshift32(uint32_t *st) {
    uint32_t x = *st;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *st = x;
    return x;
}

static uint32_t crc32_update(uint32_t crc, uint8_t b) {
    crc ^= (uint32_t)b;
    for (int i = 0; i < 8; ++i) {
        crc = (crc >> 1) ^ (0xEDB88320u & (uint32_t)(-(int32_t)(crc & 1u)));
    }
    return crc;
}

/* --- 64 KB SRAM Buffer for Pure Silicon TRNG Acquisition (Zero USB Stalls) --- */
#define RNG_MAX_WORDS 16384u
static uint32_t rng_buf[RNG_MAX_WORDS];

static void cmd_dump_rng(void) {
    uint32_t count = usb_rx_u32();
    uint32_t wait_cyc = usb_rx_u32();
    uint8_t src = usb_rx_u8();
    if (count > RNG_MAX_WORDS) count = RNG_MAX_WORDS;

    uint32_t st = 0x2468ACE1u;
    uint32_t t0 = rd_mpccr();
    if (src == 0u) {
        if (wait_cyc == 0u) {
            for (uint32_t i = 0; i < count; ++i) {
                rng_buf[i] = REG(RNG_DATA_REG);
            }
        } else {
            uint32_t next_t = t0;
            for (uint32_t i = 0; i < count; ++i) {
                next_t += wait_cyc;
                while ((int32_t)(rd_mpccr() - next_t) < 0) {}
                rng_buf[i] = REG(RNG_DATA_REG);
            }
        }
    } else if (src == 1u) {
        for (uint32_t i = 0; i < count; ++i) {
            rng_buf[i] = xorshift32(&st);
        }
    } else if (src == 2u) {
        /* Raw un-whitened APB_SARADC_2_DATA_STATUS_REG (0x60040030) */
        uint32_t next_t = t0;
        for (uint32_t i = 0; i < count; ++i) {
            if (wait_cyc != 0u) {
                next_t += wait_cyc;
                while ((int32_t)(rd_mpccr() - next_t) < 0) {}
            }
            rng_buf[i] = REG(APB_SARADC_BASE + 0x30u);
        }
    } else {
        /* 4x unrolled tight back-to-back APB reads of RNG_DATA_REG */
        for (uint32_t i = 0; i + 3u < count; i += 4u) {
            uint32_t a = REG(RNG_DATA_REG);
            uint32_t b = REG(RNG_DATA_REG);
            uint32_t c = REG(RNG_DATA_REG);
            uint32_t d = REG(RNG_DATA_REG);
            rng_buf[i] = a;
            rng_buf[i + 1u] = b;
            rng_buf[i + 2u] = c;
            rng_buf[i + 3u] = d;
        }
    }
    uint32_t dt = rd_mpccr() - t0;

    uint32_t hdr[3] = { 0x30314E52u, dt, count }; /* "RN10" */
    usb_tx_u32_buf(hdr, 3u);
    usb_tx_u32_buf(rng_buf, count);
}

/* --- 32-Spin Frustrated Ising / p-bit Glauber Solver --- */
static int32_t ising_energy(uint32_t mask) {
    int32_t e = 0;
    for (uint32_t m = 0; m < ISING_M; ++m) {
        uint32_t su = (mask >> ISING_EDGE_U[m]) & 1u;
        uint32_t sv = (mask >> ISING_EDGE_V[m]) & 1u;
        int32_t w = (int32_t)ISING_EDGE_W[m];
        e += (su == sv) ? -w : w;
    }
    return e;
}

static inline int32_t local_field(uint32_t mask, uint32_t i) {
    int32_t f = 0;
    uint32_t deg = ISING_DEG[i];
    for (uint32_t k = 0; k < deg; ++k) {
        uint32_t nb = ISING_NBR[i][k];
        int32_t w = (int32_t)ISING_W[i][k];
        f += ((mask >> nb) & 1u) ? w : -w;
    }
    return f;
}

typedef struct {
    uint32_t cycles;
    int16_t best_e;
    int16_t final_e;
    uint32_t best_mask;
    uint32_t rng_reads;
} ising_trial_t;

#define ISING_MAX_TRIALS 128u
static ising_trial_t ising_out[ISING_MAX_TRIALS];

static inline uint32_t next_hw_word(uint32_t wait_cyc, uint32_t *reads) {
    if (wait_cyc != 0u) {
        delay_cycles(wait_cyc);
    }
    (*reads)++;
    return REG(RNG_DATA_REG);
}

static void cmd_ising_bench(void) {
    /* mode:
     *   0 = HW_TRNG (0x600260B0, paced by wait_cyc per 32-bit word, 4 spins/word)
     *   1 = SW_PRNG (xorshift32 in registers, 4 spins/word, fixed seed per trial)
     *   2 = HYBRID  (1 paced HW TRNG seed per trial + SW xorshift32 expansion)
     *   3 = GREEDY  (deterministic 1-flip descent, zero randomness)
     *   4 = RAW_SAR (un-whitened APB_SARADC_2_DATA_STATUS_REG LSBs, 8 reads/byte)
     */
    uint8_t mode = usb_rx_u8();
    uint32_t wait_cyc = usb_rx_u32();
    uint16_t n_trials = usb_rx_u16();
    uint16_t n_sweeps = usb_rx_u16();
    uint32_t seed = usb_rx_u32();
    if (n_trials > ISING_MAX_TRIALS) n_trials = ISING_MAX_TRIALS;
    if (n_sweeps == 0u) n_sweeps = 128u;

    uint32_t init_gen = seed ? seed : 0xCAFEBABEu;
    uint32_t total_t0 = rd_mpccr();

    for (uint16_t tr = 0; tr < n_trials; ++tr) {
        /* Paired initial spin state: identical across all modes for trial tr */
        uint32_t mask = xorshift32(&init_gen);
        uint32_t prng_st = (seed ^ ((uint32_t)(tr + 1u) * 0x9E3779B9u)) | 1u;
        uint32_t reads = 0u;

        uint32_t t0 = rd_mpccr();
        if (mode == 2u) {
            /* Hybrid: 1 hardware physical seed draw, then software PRNG */
            uint32_t s = next_hw_word(wait_cyc, &reads);
            prng_st = (s != 0u) ? s : 0x13579BDFu;
        }

        int32_t best_e = ising_energy(mask);
        uint32_t best_mask = mask;

        if (mode == 3u) {
            /* Deterministic 1-flip greedy descent */
            for (uint16_t sw = 0; sw < n_sweeps; ++sw) {
                uint32_t changed = 0u;
                for (uint32_t i = 0; i < ISING_N; ++i) {
                    int32_t f = local_field(mask, i);
                    int32_t si = ((mask >> i) & 1u) ? 1 : -1;
                    if (si * f < 0) {
                        mask ^= (1u << i);
                        changed = 1u;
                    }
                }
                if (!changed) break;
            }
            best_e = ising_energy(mask);
            best_mask = mask;
        } else {
            /* Stochastic p-bit Glauber annealing across 16 beta stages */
            for (uint16_t sw = 0; sw < n_sweeps; ++sw) {
                uint32_t stage = ((uint32_t)sw * ISING_STAGES) / n_sweeps;
                if (stage >= ISING_STAGES) stage = ISING_STAGES - 1u;
                const uint8_t *lut = ISING_PROB_LUT[stage];

                /* 32 spins = 8 chunks of 4 spins, 1 x 32-bit random word per 4 spins */
                for (uint32_t base = 0; base < ISING_N; base += 4u) {
                    uint32_t rw;
                    if (mode == 0u) {
                        rw = next_hw_word(wait_cyc, &reads);
                    } else if (mode == 4u) {
                        /* Pack 32 raw un-whitened SAR ADC2 LSBs (zero digital whitening) */
                        rw = 0u;
                        for (uint32_t b = 0; b < 32u; ++b) {
                            if (wait_cyc != 0u) delay_cycles(wait_cyc);
                            uint32_t raw_adc = REG(APB_SARADC_BASE + 0x30u);
                            rw |= ((raw_adc & 1u) << b);
                            reads++;
                        }
                    } else {
                        rw = xorshift32(&prng_st);
                        reads++;
                    }
                    for (uint32_t j = 0; j < 4u; ++j) {
                        uint32_t i = base + j;
                        int32_t f = local_field(mask, i);
                        uint8_t thresh = lut[f + ISING_FIELD_MAX];
                        uint8_t u8 = (uint8_t)((rw >> (j * 8u)) & 0xFFu);
                        if (u8 < thresh) {
                            mask |= (1u << i);
                        } else {
                            mask &= ~(1u << i);
                        }
                    }
                }
                int32_t e = ising_energy(mask);
                if (e < best_e) {
                    best_e = e;
                    best_mask = mask;
                }
            }
        }
        uint32_t trial_cyc = rd_mpccr() - t0;
        int32_t final_e = ising_energy(mask);

        ising_out[tr].cycles = trial_cyc;
        ising_out[tr].best_e = (int16_t)best_e;
        ising_out[tr].final_e = (int16_t)final_e;
        ising_out[tr].best_mask = best_mask;
        ising_out[tr].rng_reads = reads;
    }

    uint32_t total_cyc = rd_mpccr() - total_t0;
    uint32_t hdr[3] = { 0x30315349u, total_cyc, (uint32_t)n_trials }; /* "IS10" */
    usb_tx_u32_buf(hdr, 3u);
    usb_tx_bytes((const uint8_t *)ising_out, (uint32_t)n_trials * (uint32_t)sizeof(ising_trial_t));
}

/* --- Phase-Locked Crystal Beacon Emitter --- */
static void cmd_beacon(void) {
    uint32_t n_beacons = usb_rx_u32();
    uint32_t interval_cyc = usb_rx_u32();
    uint32_t target = rd_mpccr();
    for (uint32_t seq = 0; seq < n_beacons; ++seq) {
        if (seq > 0u) {
            target += interval_cyc;
            while ((int32_t)(rd_mpccr() - target) < 0) {}
        }
        uint32_t now = rd_mpccr();
        uint32_t pkt[3] = { 0x30314342u, seq, now }; /* "BC10" */
        usb_tx_u32_buf(pkt, 3u);
    }
}

/* --- Non-Binary Pulse-Interval / Timing Modulation Transmitter --- */
static void cmd_timing_tx(void) {
    uint32_t n_syms = usb_rx_u32();
    uint32_t base_cyc = usb_rx_u32();
    uint32_t step_cyc = usb_rx_u32();
    uint8_t alpha = usb_rx_u8();
    uint32_t seed = usb_rx_u32();
    if (alpha < 2u) alpha = 2u;

    uint32_t st = seed ? seed : 0x12345678u;
    uint32_t crc = 0xFFFFFFFFu;

    /* Sync pulse 0x55 marks exact t=0 */
    uint32_t t0 = rd_mpccr();
    uint32_t prev = t0;
    usb_tx_pulse(0x55u);

    for (uint32_t k = 0; k < n_syms; ++k) {
        uint8_t sym = (uint8_t)(xorshift32(&st) & ((uint32_t)alpha - 1u));
        crc = crc32_update(crc, sym);
        uint32_t gap = base_cyc + (uint32_t)sym * step_cyc;
        uint32_t target = prev + gap;
        while ((int32_t)(rd_mpccr() - target) < 0) {}
        prev = target;
        usb_tx_pulse(0xAAu);
    }
    uint32_t total_cyc = rd_mpccr() - t0;
    delay_cycles(3200000u); /* 20 ms quiet guard before summary */
    uint32_t end_pkt[3] = { 0x30314D54u, total_cyc, crc ^ 0xFFFFFFFFu }; /* "TM10" */
    usb_tx_u32_buf(end_pkt, 3u);
}

/* --- Classical Binary Framing Transmitter (Baseline Control) --- */
static void cmd_binary_tx(void) {
    uint32_t n_bytes = usb_rx_u32();
    uint32_t seed = usb_rx_u32();
    uint32_t st = seed ? seed : 0x12345678u;
    uint32_t crc = 0xFFFFFFFFu;

    uint32_t t0 = rd_mpccr();
    uint32_t hdr[2] = { 0x30315246u, n_bytes }; /* "FR10" */
    usb_tx_u32_buf(hdr, 2u);

    uint8_t chunk[64];
    uint32_t rem = n_bytes;
    while (rem > 0u) {
        uint32_t take = (rem > 64u) ? 64u : rem;
        for (uint32_t i = 0; i < take; ++i) {
            uint8_t b = (uint8_t)(xorshift32(&st) & 0xFFu);
            chunk[i] = b;
            crc = crc32_update(crc, b);
        }
        usb_tx_bytes(chunk, take);
        rem -= take;
    }
    uint32_t tx_cyc = rd_mpccr() - t0;
    uint32_t trl[2] = { crc ^ 0xFFFFFFFFu, tx_cyc };
    usb_tx_u32_buf(trl, 2u);
}

/* --- On-Chip Intrinsic Timer Stability Cross-Check (mpccr vs TIMG0 XTAL) --- */
static void cmd_internal_jitter(void) {
    uint32_t n_samp = usb_rx_u32();
    uint32_t step_cyc = usb_rx_u32();
    if (n_samp > 512u) n_samp = 512u;

    (void)rd_timg0_lo();
    uint32_t target = rd_mpccr();
    for (uint32_t i = 0; i < n_samp; ++i) {
        target += step_cyc;
        while ((int32_t)(rd_mpccr() - target) < 0) {}
        uint32_t c = rd_mpccr();
        uint32_t t = rd_timg0_lo();
        rng_buf[2u * i] = c;
        rng_buf[2u * i + 1u] = t;
    }
    uint32_t hdr[2] = { 0x3031544Au, n_samp }; /* "JT10" */
    usb_tx_u32_buf(hdr, 2u);
    usb_tx_u32_buf(rng_buf, 2u * n_samp);
}

void c3_main(void) {
    hw_init();
    delay_cycles(3200000u); /* 20 ms settle after ROM load_ram handoff */

    /* Drain any leftover ROM SLIP RX bytes */
    while (REG(USB_JTAG_BASE + 0x04u) & 4u) {
        (void)REG(USB_JTAG_BASE + 0x00u);
    }

    for (;;) {
        uint8_t cmd = usb_rx_u8();
        if (cmd == (uint8_t)'P') {
            uint32_t resp[4] = {
                0x30313343u, /* "C310" */
                rd_mpccr(),
                REG(RTC_CNTL_BASE + 0x70u),
                REG(APB_SARADC_BASE + 0x04u)
            };
            usb_tx_u32_buf(resp, 4u);
        } else if (cmd == (uint8_t)'X') {
            all_entropy_off();
            static const uint8_t ok[4] = {'O', 'K', 'X', '\n'};
            usb_tx_bytes(ok, 4u);
        } else if (cmd == (uint8_t)'0') {
            sar_entropy_off();
            static const uint8_t ok[4] = {'O', 'K', '0', '\n'};
            usb_tx_bytes(ok, 4u);
        } else if (cmd == (uint8_t)'1') {
            sar_entropy_clk8m_only();
            static const uint8_t ok[4] = {'O', 'K', '1', '\n'};
            usb_tx_bytes(ok, 4u);
        } else if (cmd == (uint8_t)'2') {
            sar_entropy_on();
            static const uint8_t ok[4] = {'O', 'K', '2', '\n'};
            usb_tx_bytes(ok, 4u);
        } else if (cmd == (uint8_t)'R') {
            cmd_dump_rng();
        } else if (cmd == (uint8_t)'I') {
            cmd_ising_bench();
        } else if (cmd == (uint8_t)'B') {
            cmd_beacon();
        } else if (cmd == (uint8_t)'T') {
            cmd_timing_tx();
        } else if (cmd == (uint8_t)'F') {
            cmd_binary_tx();
        } else if (cmd == (uint8_t)'J') {
            cmd_internal_jitter();
        }
    }
}
