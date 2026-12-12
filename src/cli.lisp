(in-package #:orgsite)
(defun serve-command (invocation) (serve-site (cl-cli:positional-value invocation :docs-dir) (cl-cli:option-value invocation :port) (cl-cli:invocation-stderr invocation)))
(defun build-command (invocation)
  (build-site (cl-cli:positional-value invocation :docs-dir)
              (cl-cli:positional-value invocation :out-dir)
              (cl-cli:invocation-stderr invocation)))
(defun app ()
  (cl-cli:make-app
   :name "orgsite" :version "0.1.0"
   :summary "Generate static sites from Org files."
   :require-command t
   :commands (list (cl-cli:make-command :name "build" :handler #'build-command
                    :positionals (list (cl-cli:make-positional :key :docs-dir :required-p t)
                                       (cl-cli:make-positional :key :out-dir :required-p t)))
                   (cl-cli:make-command :name "serve" :handler #'serve-command
                    :positionals (list (cl-cli:make-positional :key :docs-dir :required-p t))
                    :options (list (cl-cli:make-option :name "port" :kind :value :type :integer :default 8000))))))
(defun main ()
  (uiop:quit (cl-cli:run-app (app) :argv (cl-cli:application-argv) :usage-exit-code 2)))
