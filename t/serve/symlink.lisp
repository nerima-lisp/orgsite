(in-package #:orgsite-build-test)

(cl-weave:describe "static serving"
  (cl-weave:it "does not serve symlinks outside the output directory"
    (fixture
     (lambda (root docs out)
       (declare (ignore docs))
       (let* ((secret (merge-pathnames "secret.txt" root))
              (link (merge-pathnames "escape.txt" out))
              (listener nil)
              (thread nil))
         (file-text secret "outside-secret")
         (ensure-directories-exist link)
         (sb-posix:symlink (namestring secret) (namestring link))
         (unwind-protect
              (progn
                (setf listener (http-kit/network:open-http-tcp-listener :host "127.0.0.1" :port 0))
                (setf thread (sb-thread:make-thread
                              (lambda ()
                                (http-kit/network:serve-http1-listener
                                 listener (http-kit/network:make-static-file-handler out)
                                 :max-connections 1 :session-options (list :max-requests 1)))))
                (let ((response (serve-request (http-kit/network:http-network-listener-port listener) "/escape.txt")))
                  (cl-weave:expect (search "HTTP/1.1 404" response) :to-be-truthy)
                  (cl-weave:expect (search "outside-secret" response) :to-be-falsy))
                (sb-thread:join-thread thread)
                (setf thread nil))
           (when listener (http-kit/network:close-http-tcp-listener listener))
           (when (and thread (sb-thread:thread-alive-p thread))
             (sb-thread:terminate-thread thread)
             (sb-thread:join-thread thread :default nil))))))))
