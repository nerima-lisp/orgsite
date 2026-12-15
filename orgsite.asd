(in-package #:asdf-user)
(defsystem "orgsite"
  :description "Org-based static site generator"
  :author "nerima-lisp"
  :license "MIT"
  :version "0.1.0"
  :depends-on ("sb-posix" "cl-org-kit" "cl-cli" "cl-json-kit" "cl-http-kit/network")
  :pathname "src"
  :serial t
  :components ((:file "package") (:file "model") (:file "config") (:file "links") (:file "slug")
               (:file "render") (:file "site") (:file "theme")
               (:module "highlight" :serial t :components ((:file "lisp") (:file "shell") (:file "nix")))
               (:file "search-index") (:file "seo") (:file "serve") (:file "cli"))
  :build-operation "program-op"
  :build-pathname "orgsite"
  :entry-point "orgsite:main"
  :in-order-to ((test-op (test-op "orgsite/test"))))

(defsystem "orgsite/test"
  :description "Test system for orgsite."
  :author "nerima-lisp"
  :license "MIT"
  :version "0.1.0"
  :depends-on ("orgsite" "cl-weave")
  :pathname "t"
  :serial t
  :components ((:module "build" :serial t
                :components ((:file "tests") (:file "render-tests") (:file "review-tests")
                             (:file "subscript-tests") (:file "option-tests")
                             (:file "spacing-tests") (:file "config-utf8-tests")
                             (:file "docs-path-tests")))
               (:module "serve" :serial t
                :components ((:file "tests") (:file "symlink") (:file "regressions")
                             (:file "signal"))))
  :perform (test-op (o s)
             (declare (ignore o s))
             (unless (uiop:symbol-call :cl-weave :run-all :reporter :spec :pass-with-no-tests nil)
               (error "orgsite tests failed"))))
