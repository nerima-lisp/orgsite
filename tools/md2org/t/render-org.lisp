(require :asdf)
(asdf:load-system "cl-org-kit")
(let ((source (uiop:read-file-string (first (uiop:command-line-arguments)))))
  (write-string (org-kit:export-org (org-kit:parse-org source) :html :body-only t)))
