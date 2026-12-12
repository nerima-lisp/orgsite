(in-package #:orgsite-build-test)

(cl-weave:describe "serve interrupt"
  (cl-weave:it "cleans up after SIGINT without a backtrace"
    (fixture
     (lambda (root docs out)
       (declare (ignore out))
       (init-site docs)
       (let* ((log (merge-pathnames "child.log" root))
              (asd (merge-pathnames "orgsite.asd" *test-root*))
              (command (list (namestring sb-ext:*runtime-pathname*) "--noinform" "--non-interactive"
                             "--eval" "(require :asdf)"
                             "--eval" (format nil "(push #P~S asdf:*central-registry*)" (namestring *test-root*))
                             "--eval" (format nil "(asdf:load-asd ~S)" (namestring asd))
                             "--eval" "(asdf:load-system \"orgsite\")"
                             "--eval" (format nil "(uiop:quit (orgsite::serve-site ~S 0 *error-output*))" (namestring docs))))
              (process nil))
         (unwind-protect
              (progn
                (setf process (uiop:launch-program command :output log :error-output :output :if-output-exists :supersede))
                (unless (loop repeat 400
                              for text = (when (probe-file log) (uiop:read-file-string log))
                              when (and text (search "serving on" text)) return t
                              while (uiop:process-alive-p process) do (sleep 0.05))
                  (error "Server did not start: ~A" (uiop:read-file-string log)))
                (sb-posix:kill (uiop:process-info-pid process) sb-posix:sigint)
                (unless (loop repeat 200 until (not (uiop:process-alive-p process)) do (sleep 0.05) finally (return (not (uiop:process-alive-p process))))
                  (error "Server did not exit after SIGINT"))
                (cl-weave:expect (uiop:wait-process process) :to-be 0)
                (cl-weave:expect (search "Unhandled" (uiop:read-file-string log)) :to-be-falsy)
                (setf process nil))
           (when process (uiop:terminate-process process :urgent t) (uiop:wait-process process))))))))
