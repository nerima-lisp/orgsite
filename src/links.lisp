(in-package #:orgsite)

(defstruct source-record page document ids)
(defvar *source-records* nil)
(defvar *site-favicon* nil)

(defun path-components (path)
  (remove "" (uiop:split-string path :separator "/") :test #'string=))

(defun resolve-source-path (parent path)
  (when (and (stringp path) (plusp (length path))
             (not (char= (char path 0) #\/)) (not (find #\\ path)))
    (let ((parts (reverse (butlast (path-components parent)))) (valid t))
      (dolist (part (uiop:split-string path :separator "/"))
        (cond ((or (string= part "") (string= part ".")))
              ((string= part "..") (if parts (pop parts) (setf valid nil)))
              (t (push part parts))))
      (when valid (format nil "~{~A~^/~}" (reverse parts))))))

(defun page-url-for-source (source)
  (when (and (safe-source-path-p source) (uiop:string-suffix-p source ".org"))
    (if (string= source "index.org") ""
        (let ((without-extension (subseq source 0 (- (length source) 4))))
          (if (uiop:string-suffix-p without-extension "/index")
              (subseq without-extension 0 (- (length without-extension) 5))
              (concatenate (quote string) without-extension "/"))))))

(defun relative-page-url (from to)
  (let ((a (path-components from)) (b (path-components to)))
    (loop while (and a b (string= (first a) (first b))) do (pop a) (pop b))
    (let ((result (format nil "~{~A~}~{~A/~}" (make-list (length a) :initial-element "../") b)))
      (if (zerop (length result)) "./" result))))

(defun file-link-path (link)
  (let* ((path (org-kit:node-property link :path)) (search (search "::" path)))
    (if search (subseq path 0 search) path)))

(defun source-record-for-path (path)
  (find path *source-records* :key (lambda (record) (page-source-path (source-record-page record)))
        :test #'equal))

(defun resolve-file-document (path parent)
  (let* ((resolved (resolve-source-path parent path))
         (record (and resolved (source-record-for-path resolved))))
    (and record (source-record-document record))))

(defun favicon-link-p (record link)
  (and *site-favicon*
       (string-equal (org-kit:node-property link :type) "file")
       (not (search "::" (org-kit:node-property link :path)))
       (equal "assets/favicon.svg"
              (resolve-source-path (page-source-path (source-record-page record))
                                   (file-link-path link)))))

(defun link-href (record link target)
  (when (favicon-link-p record link)
    (return-from link-href
      (format nil "~{~A~}assets/favicon.svg"
              (make-list (length (path-components (page-url-path (source-record-page record))))
                         :initial-element "../"))))
  (let* ((page (source-record-page record))
         (path (file-link-path link))
         (other (if (zerop (length path)) record
                    (source-record-for-path (resolve-source-path (page-source-path page) path))))
         (id (and target other (gethash target (source-record-ids other)))))
    (when other
      (concatenate 'string
                   (if (eq other record) "" (relative-page-url (page-url-path page)
                                                                  (page-url-path (source-record-page other))))
                   (if id (concatenate 'string "#" id) "")))))

(defun check-links (record)
  (let* ((document (source-record-document record))
         (path (page-source-path (source-record-page record))))
    (dolist (link (nodes-of-type (org-kit:document-root document) :link))
      (let ((type (org-kit:node-property link :type)))
        (when (and (member type '("file" "fuzzy" "custom-id" "id" "radio") :test #'equalp)
                   (not (favicon-link-p record link)))
          (handler-case
              (let* ((resolution (org-kit:resolve-link link document :file-resolver #'resolve-file-document))
                     (target (org-kit:link-resolution-target resolution)))
                (unless (and (eq :resolved (org-kit:link-resolution-status resolution))
                             (or (not (string-equal type "file"))
                                 (link-href record link target)))
                  (build-error path (node-line link) "Unresolved link ~A" (org-kit:node-property link :path))))
            (org-kit:org-kit-error (condition)
              (build-error path (node-line link) "~A" (org-kit:org-kit-error-message condition)))))))))
