(in-package #:orgsite-build-test)

(cl-weave:describe "configuration decoding"
  (cl-weave:it "reports invalid UTF-8 in orgsite.org"
    (fixture
     (lambda (root docs out)
       (declare (ignore root))
       (init-site docs)
       (with-open-file (stream (merge-pathnames "orgsite.org" docs) :direction :output
                        :if-exists :supersede :element-type (quote (unsigned-byte 8)))
         (map nil (lambda (char) (write-byte (char-code char) stream)) "#+TITLE: t")
         (write-byte 255 stream))
       (file-text (merge-pathnames "marker" out) "preserved")
       (multiple-value-bind (status errors) (build docs out)
         (cl-weave:expect status :to-be 1)
         (cl-weave:expect (search "orgsite.org:1: Invalid UTF-8" errors) :to-be-truthy)
         (cl-weave:expect (uiop:read-file-string (merge-pathnames "marker" out)) :to-equal "preserved"))))))
