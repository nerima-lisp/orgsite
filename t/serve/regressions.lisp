(in-package #:orgsite-build-test)

(cl-weave:describe "serve regressions"
  (cl-weave:it "compares source names case sensitively and file bytes by value"
    (let ((lower (list nil (list (cons "guide/handlers.org" (vector 1 2)))))
          (upper (list nil (list (cons "guide/Handlers.org" (vector 1 2)))))
          (same (list nil (list (cons "guide/handlers.org" (vector 1 2)))))
          (changed (list nil (list (cons "guide/handlers.org" (vector 1 3))))))
      (cl-weave:expect (orgsite::serve-snapshot-equal-p lower upper) :to-be-falsy)
      (cl-weave:expect (orgsite::serve-snapshot-equal-p lower same) :to-be-truthy)
      (cl-weave:expect (orgsite::serve-snapshot-equal-p lower changed) :to-be-falsy)))
  (cl-weave:it "returns an error for an unreadable source and recovers"
    (fixture
     (lambda (root docs out)
       (declare (ignore out))
       (init-site docs)
       (let ((source (merge-pathnames "src/index.org" docs))
             (log (merge-pathnames "serve.log" root))
             (thread nil))
         (unwind-protect
              (with-open-file (stderr log :direction :output :if-exists :supersede)
                (setf thread (sb-thread:make-thread (lambda () (orgsite::serve-site docs 0 stderr))))
                (let* ((line (loop repeat 200 for text = (when (probe-file log) (uiop:read-file-string log))
                                   when (and text (search "serving on" text)) return text do (sleep 0.05)))
                       (port (and line (parse-integer line :start (1+ (position #\: line :from-end t)) :junk-allowed t))))
                  (unless port (error "Server did not start"))
                  (progn
                    (let ((renamed (merge-pathnames "src/Index.org" docs)))
                      (sb-posix:rename (namestring source) (namestring renamed))
                      (unwind-protect
                           (cl-weave:expect (search "HTTP/1.1 500" (serve-request port "/")) :to-be-truthy)
                        (sb-posix:rename (namestring renamed) (namestring source))))
                    (cl-weave:expect (search "HTTP/1.1 200" (serve-request port "/")) :to-be-truthy)
                    (sb-posix:chmod (namestring source) 0))
                  (let ((response (handler-case (serve-request port "/") (error () ""))))
                    (cl-weave:expect (search "HTTP/1.1 500" response) :to-be-truthy)
                    (cl-weave:expect (search "index.org" response) :to-be-truthy))
                  (sb-posix:chmod (namestring source) #o644)
                  (cl-weave:expect (search "HTTP/1.1 200" (serve-request port "/")) :to-be-truthy)))
           (sb-posix:chmod (namestring source) #o644)
           (when (and thread (sb-thread:thread-alive-p thread))
             (sb-thread:terminate-thread thread)
             (sb-thread:join-thread thread :default nil)))))))
  (cl-weave:it "fails immediately for a missing docs directory"
    (fixture
     (lambda (root docs out)
       (declare (ignore root out))
       (let ((stderr (make-string-output-stream)))
         (cl-weave:expect (orgsite::serve-site docs -1 stderr) :to-be 2)
         (cl-weave:expect (orgsite::serve-site docs 0 stderr) :to-be 1))))))
