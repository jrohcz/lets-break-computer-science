#ifndef PD6_RECEIVER_H
#define PD6_RECEIVER_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum { PD_HEADER = 6, PD_CODE = 256, PD_FRAME = 1024, PD_CRC = 4,
       PD_MAX = PD_HEADER + PD_CODE + PD_FRAME + PD_CRC };
enum pd_status { PD_OK, PD_BAD, PD_OLED, PD_TIMEOUT };

/* Everything below this line is shared by the target and native tests. */
bool pd_valid(const uint8_t *raw, size_t size);
enum pd_status pd_run(uint8_t *raw, size_t size);
enum pd_status pd_session(void);

/* Platform boundary. Absolute deadlines are offsets from the latest io_epoch(). */
void io_epoch(void);
int io_read(uint32_t within_ms);
void io_write(const char *text);
bool io_bus(bool data, const uint8_t *bytes, size_t size);
void io_led(bool on);
void io_wait(uint32_t ms);
void io_sleep(void);
#endif
