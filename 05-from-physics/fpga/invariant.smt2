; Appended to the actual Yosys transition relation for population.v.
; Free values s,t and j denote a possible counterexample, including RAM.
(declare-const s |population_s|)
(declare-const t |population_s|)
(declare-const j (_ BitVec 14))
(assert (|population_h| s))
(assert (|population_h| t))
(assert (|population_t| s t))
(define-fun word ((x |population_s|) (a (_ BitVec 14))) (_ BitVec 6)
    (select (|population_m store| x) a))
(define-fun fresh ((x |population_s|)) Bool
    (and (not (|population_n pending| x)) (not (|population_n result_valid| x))
         (not (|population_n bypass| x)) (= #x0000 (|population_n count| x))))
(define-fun erase ((x |population_s|)) Bool
    (and (not (|population_n ready| x)) (fresh x)
         (=> (bvult j (|population_n clear_addr| x)) (= #b000000 (word x j)))))
(define-fun consistent ((x |population_s|)) Bool
    (=> (and (|population_n pending| x) (distinct (|population_n select_bits| x) #b000))
        (= (|population_n old_pair| x) (word x (|population_n previous| x)))))
(define-fun zero () (_ BitVec 14) (_ bv0 14))
(define-fun step () (_ BitVec 14) (_ bv1 14))
(define-fun reset () Bool (|population_n reset| s))
(define-fun clearing () Bool (and (not reset) (erase s)))
(define-fun active () Bool
    (and (not reset) (|population_n ready| s) (consistent s)))

(define-fun init-ok () Bool (and (erase t) (= (|population_n clear_addr| t) zero)))
(define-fun clear-ok () Bool
    (and (= (|population_n clear_addr| t) (bvadd (|population_n clear_addr| s) step))
         (= (|population_n ready| t) (= (|population_n clear_addr| s) (bvnot zero)))
         (ite (|population_n ready| t)
              (and (fresh t) (consistent t) (= (word t j) #b000000))
              (erase t))))
(define-fun accept-ok () Bool
    (and (|population_n ready| t)
         (= (|population_n valid| s) (|population_n pending| t))
         (= (|population_n pending| s) (|population_n result_valid| t))
         (=> (|population_n valid| s)
             (and (= (|population_n select_bits| t) (|population_n mask| s))
                  (= (|population_n set_bit| t) (|population_n value| s))
                  (= (concat (|population_n previous| t)
                             (ite (|population_n lane| t) #b1 #b0))
                     (|population_n person| s))))))

; Independently specify the commit. It uses actual stored data, regardless
; of the choice of RAM pipeline or any optimization of redundant writes.
(define-fun a () (_ BitVec 14) (|population_n previous| s))
(define-fun before () (_ BitVec 6) (word s a))
(define-fun flags () (_ BitVec 6)
    (ite (|population_n lane| s) (concat (|population_n select_bits| s) #b000)
                                 (concat #b000 (|population_n select_bits| s))))
(define-fun after () (_ BitVec 6)
    (ite (|population_n pending| s)
        (ite (|population_n set_bit| s) (bvor flags before) (bvand (bvnot flags) before))
        before))
(define-fun weight ((w (_ BitVec 6))) (_ BitVec 16)
    (bvadd (ite (= ((_ extract 5 3) w) #b111) #x0001 #x0000)
           (ite (= ((_ extract 2 0) w) #b111) #x0001 #x0000)))
(define-fun write-ok () Bool (= (word t j) (ite (= j a) after (word s j))))
(define-fun sum-ok () Bool
    (= (bvsub (|population_n count| t) (|population_n count| s))
       (bvsub (weight after) (weight before))))
(define-fun forward-ok () Bool (consistent t))
(define-fun economy-ok () Bool
    (and (= (|population_n write_cell| s) (distinct before after))
         (=> (or (not (|population_n valid| s)) (= (|population_n mask| s) #b000))
             (not (|population_n fetch| s)))))
