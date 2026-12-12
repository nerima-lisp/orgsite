(in-package #:orgsite)

(defun highlight-shell (source)
  (highlight-tokenize source #\# '("if" "then" "else" "elif" "fi" "for" "while"
                                   "do" "done" "case" "esac" "in" "function")))
