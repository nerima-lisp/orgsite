(in-package #:orgsite)

(defvar *render-record* nil)

(defun html-escape (string)
  (with-output-to-string (out)
    (loop for c across string do
      (case c
        (#\& (write-string "&amp;" out))
        (#\< (write-string "&lt;" out))
        (#\> (write-string "&gt;" out))
        (#\" (write-string "&quot;" out))
        (otherwise (write-char c out))))))

(defun render-headline (node view frame context)
  (declare (ignore frame))
  (let* ((html (org-kit:export-render-parent-view context view))
         (id (gethash node (source-record-ids *render-record*)))
         (level (1+ (org-kit:node-property node :level)))
         (end (search (format nil "</h~D>" level) html)))
    (if (and id end (<= 2 level 3))
        (concatenate 'string (subseq html 0 end)
                     " <a class=\"permalink\" href=\"#" (html-escape id)
                     "\" aria-label=\"Permalink\">#</a>" (subseq html end))
        html)))

(defun render-source-block (node view frame context)
  (declare (ignore frame))
  (let* ((html (org-kit:export-render-parent-view context view))
         (language (or (org-kit:node-property node :language) ""))
         (source (or (org-kit:node-property node :value) ""))
         (highlight (highlight-code language source))
         (begin (search "<code>" html))
         (end (and begin (search "</code>" html :start2 (+ begin 6)))))
    (if (and begin end)
        (concatenate (quote string) "<div class=\"code-wrap\"><div class=\"code-header\"><span>" (html-escape language) "</span><button class=\"copy\" type=\"button\" hidden>Copy</button></div>" (subseq html 0 begin) "<code class=\"language-" (html-escape language) "\">" (or highlight (subseq html (+ begin 6) end)) (subseq html end) "</div>")
        html)))

(defun render-target (node view frame context)
  (declare (ignore frame))
  (let* ((html (org-kit:export-render-parent-view context view))
         (start (search "id=\"" html))
         (end (and start (position #\" html :start (+ start 4)))))
    (when end
      (setf (gethash node (source-record-ids *render-record*))
            (subseq html (+ start 4) end)))
    html))

(org-kit:register-derived-export-backend
 :orgsite :html
 :filters (list (cons :options
                      (list (lambda (options context)
                              (declare (ignore context))
                              (append (list (cons :^ "{}") (cons :toc nil) (cons :num nil) (cons :heading-depth 2)) options)))))
 :transcoders (list (cons :headline (function render-headline))
                    (cons :src-block (function render-source-block))
                    (cons :special-block
                          (lambda (node view frame context)
                            (declare (ignore frame))
                            (let* ((html (org-kit:export-render-parent-view context view))
                                   (begin (position #\> html))
                                   (end (search "</div>" html :from-end t))
                                   (kind (string-downcase (org-kit:node-property node :type)))
                                   (parameter (org-kit:node-property node :parameters))
                                   (title (if (and parameter (plusp (length parameter))) parameter (string-capitalize kind))))
                              (if (and begin end)
                                  (concatenate (quote string) "<aside class=\"admonition " (html-escape kind) "\"><p class=\"admonition-title\">" (html-escape title) "</p>" (subseq html (1+ begin) end) "</aside>")
                                  html))))
                    (cons :target (function render-target))
                    (cons :radio-target (function render-target))))

(defun render-body (record)
  (let ((*render-record* record))
    (org-kit:export-org
     (source-record-document record) :orgsite :body-only t
     :file-resolver #'resolve-file-document
     :heading-id-function (lambda (node) (gethash node (source-record-ids record)))
     :link-href-function (lambda (node target) (link-href record node target)))))
