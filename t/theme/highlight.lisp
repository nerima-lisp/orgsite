(defpackage :orgsite (:use :cl))
(load "src/highlight/lisp.lisp")
(load "src/highlight/shell.lisp")
(load "src/highlight/nix.lisp")
(assert (string= "echo <span class=\"tok-string\">'# literal'</span>"
                 (orgsite::highlight-code "shell" "echo '# literal'")))
(format t "1 highlight test passed.~%")
