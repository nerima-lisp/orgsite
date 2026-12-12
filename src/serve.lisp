(in-package #:orgsite)

(defun serve-snapshot (docs)
  (let* ((*build-errors* nil)
         (config (merge-pathnames "orgsite.org" docs))
         (files (append (when (probe-file config) (list config))
                        (recursive-files (merge-pathnames "src/" docs)))))
    (list *build-errors*
          (loop for file in (sort files (function string<) :key (function namestring))
                collect (cons (namestring file)
                              (with-open-file (in file :element-type (quote (unsigned-byte 8)))
                                (let ((bytes (make-array (file-length in) :element-type (quote (unsigned-byte 8)))))
                                  (unless (= (read-sequence bytes in) (length bytes))
                                    (error "Source changed while reading: ~A" file))
                                  bytes)))))))
(defun serve-snapshot-equal-p (a b)
  (and (equal (first a) (first b))
       (= (length (second a)) (length (second b)))
       (every (lambda (x y)
                (and (equal (car x) (car y)) (equalp (cdr x) (cdr y))))
              (second a) (second b))))

(defun serve-error-response (errors)
  (let* ((body (sb-ext:string-to-octets
                (format nil "<!doctype html><html><head><meta charset=\"utf-8\"><title>Build errors</title></head><body><pre>~A</pre></body></html>"
                        (html-escape errors))
                :external-format :utf-8)))
    (http-kit:make-http-response
     :status 500 :headers (list (http-kit:make-http-header "Content-Type" "text/html; charset=utf-8")
                                (http-kit:make-http-header "Content-Length" (write-to-string (length body))))
     :body body)))

(defun serve-site (docs-path port stderr)
  (unless (and (integerp port) (<= 0 port 65535)) (format stderr "orgsite: invalid port~%") (return-from serve-site 2))
  (unless (uiop:directory-exists-p docs-path) (format stderr "~A:1: Directory does not exist~%" docs-path) (return-from serve-site 1))
  (let* ((docs (uiop:ensure-directory-pathname (merge-pathnames docs-path (uiop:getcwd))))
         (temp (temporary-sibling (uiop:temporary-directory))) (output (merge-pathnames "site/" temp))
         (listener nil) (snapshot nil) (errors nil))
    (unwind-protect
         (handler-case
             (progn
               (ensure-directories-exist (merge-pathnames "placeholder" output))
               (labels ((refresh ()
                          (handler-case
                              (let ((current (serve-snapshot docs)))
                                (unless (and snapshot (serve-snapshot-equal-p snapshot current))
                                  (let ((messages (make-string-output-stream)))
                                    (setf snapshot current errors (unless (zerop (build-site docs output messages)) (get-output-stream-string messages))))))
                            (error (condition) (setf snapshot nil errors (format nil "~A:1: ~A~%" docs-path condition))))))
                 (refresh)
                 (let ((static (http-kit/network:make-static-file-handler output)))
                   (setf listener (http-kit/network:open-http-tcp-listener :host "127.0.0.1" :port port))
                   (format stderr "orgsite: serving on 127.0.0.1:~D~%" (http-kit/network:http-network-listener-port listener))
                   (finish-output stderr)
                   (http-kit/network:serve-http1-listener listener (lambda (request) (refresh) (if errors (serve-error-response errors) (funcall static request)))))))
           (sb-sys:interactive-interrupt () 0)
           (error (condition) (format stderr "~A:1: ~A~%" docs-path condition) 1))
      (when listener (http-kit/network:close-http-tcp-listener listener))
      (remove-build-directory temp))))
