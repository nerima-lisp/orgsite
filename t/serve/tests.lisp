(in-package #:orgsite-build-test)

(defun serve-request (port path)
  (let* ((request (http-kit:make-http-request :method "GET" :uri (format nil "http://127.0.0.1:~D/" port)))
         (stream (http-kit/network:open-http-tcp-stream request :timeout 5))
         (bytes (make-array 0 :element-type '(unsigned-byte 8) :adjustable t :fill-pointer 0)))
    (unwind-protect
         (progn
           (write-sequence (sb-ext:string-to-octets
                            (format nil "GET ~A HTTP/1.1~C~CHost: localhost~C~CConnection: close~C~C~C~C"
                                    path #\Return #\Newline #\Return #\Newline #\Return #\Newline #\Return #\Newline)
                            :external-format :utf-8) stream)
           (finish-output stream)
           (loop for byte = (read-byte stream nil nil) while byte do (vector-push-extend byte bytes))
           (sb-ext:octets-to-string bytes :external-format :utf-8))
      (http-kit/network:close-http-tcp-stream stream))))

(cl-weave:describe "orgsite serve"
  (cl-weave:it "serves, rebuilds, reports errors, and rejects paths outside the site"
    (fixture
     (lambda (root docs out)
       (declare (ignore out))
       (init-site docs (format nil "- [[file:src/index.org][Home]]~%- [[file:src/guide/handlers.org][Handlers]]"))
       (let* ((source (merge-pathnames "src/guide/handlers.org" docs))
              (log (merge-pathnames "serve.log" root))
              (thread nil))
         (file-text source (format nil "#+TITLE: Handlers~%First version.~%"))
         (unwind-protect
              (with-open-file (stderr log :direction :output :if-exists :supersede)
                (setf thread (sb-thread:make-thread (lambda () (orgsite::serve-site docs 0 stderr))))
                (let ((line (loop repeat 200
                                  for text = (when (probe-file log) (uiop:read-file-string log))
                                  when (and text (search "serving on" text)) return text
                                  do (sleep 0.05))))
                  (unless line (error "Server did not start"))
                  (let* ((port (parse-integer line :start (1+ (position #\: line :from-end t)) :junk-allowed t))
                         (first (serve-request port "/guide/handlers/")))
                    (cl-weave:expect (search "HTTP/1.1 200" first) :to-be-truthy)
                    (cl-weave:expect (search "First version." first) :to-be-truthy)
                    (dolist (path '("/../../etc/passwd" "/%2e%2e/%2e%2e/etc/passwd" "/missing/"))
                      (cl-weave:expect (search "HTTP/1.1 404" (serve-request port path)) :to-be-truthy))
                    (file-text source (format nil "#+TITLE: Handlers~%Second version.~%"))
                    (cl-weave:expect (search "Second version." (serve-request port "/guide/handlers/")) :to-be-truthy)
                    (file-text source "Missing title")
                    (let ((failure (serve-request port "/guide/handlers/")))
                      (cl-weave:expect (search "HTTP/1.1 500" failure) :to-be-truthy)
                      (cl-weave:expect (search "Missing TITLE" failure) :to-be-truthy))
                    (file-text source (format nil "#+TITLE: Handlers~%Recovered.~%"))
                    (cl-weave:expect (search "Recovered." (serve-request port "/guide/handlers/")) :to-be-truthy))))
           (when (and thread (sb-thread:thread-alive-p thread))
             (sb-thread:terminate-thread thread)
             (sb-thread:join-thread thread :default nil))))))))
