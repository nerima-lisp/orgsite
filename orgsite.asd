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
  :entry-point "orgsite:main")
