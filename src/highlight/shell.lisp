(in-package #:orgsite)

(defun highlight-shell (source)
  (highlight-tokenize source #\# (quote ("if" "then" "else" "elif" "fi" "for" "while" "do" "done" "case" "esac" "in" "function")) t))
