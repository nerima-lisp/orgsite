(in-package #:orgsite)

(defun highlight-nix (source)
  (highlight-tokenize source #\# '("let" "in" "with" "rec" "inherit" "if" "then"
                                   "else" "assert" "or")))

(defun highlight-code (language source) (when language (cond ((member language (quote ("lisp" "common-lisp")) :test (function string-equal)) (highlight-lisp source)) ((member language (quote ("sh" "bash" "shell" "console")) :test (function string-equal)) (highlight-shell source)) ((string-equal language "nix") (highlight-nix source)))))
