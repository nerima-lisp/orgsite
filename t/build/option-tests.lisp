(in-package #:orgsite-build-test)

(cl-weave:describe "page export options"
  (cl-weave:it "rejects a source attempt to override the subscript policy"
    (fixture
     (lambda (root docs out)
       (declare (ignore root))
       (init-site docs)
       (file-text (merge-pathnames "src/index.org" docs)
                  (format nil "#+TITLE: Home~%#+OPTIONS: ^:nil~%x_{2}~%"))
       (multiple-value-bind (status errors) (build docs out)
         (cl-weave:expect status :to-be 1)
         (cl-weave:expect (search "index.org:2:" errors) :to-be-truthy))))))
