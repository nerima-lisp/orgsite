(in-package #:orgsite)

(defun highlight-nix (source)
  (highlight-tokenize source #\# '("let" "in" "with" "rec" "inherit" "if" "then"
                                   "else" "assert" "or")))

(defun highlight-code (language source) (when language (let ((result (cond ((member language (quote ("lisp" "common-lisp")) :test (function string-equal)) (highlight-lisp source)) ((member language (quote ("sh" "bash" "shell" "console")) :test (function string-equal)) (highlight-shell source)) ((string-equal language "nix") (highlight-nix source))))) (when result (if (search "<span" result) result (format nil "<span class=\"tok-plain\">~A</span>" result))))))
