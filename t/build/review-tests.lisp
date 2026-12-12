(in-package #:orgsite-build-test)

(defmacro filename-test (filename)
  `(cl-weave:it ,(format nil "rejects source name ~A" filename)
     (cl-weave:expect (orgsite::page-url-for-source ,filename) :to-be-falsy)
     ,@(unless (string= filename ".org")
         `((fixture
            (lambda (root docs out)
              (declare (ignore root))
              (init-site docs)
              (file-text (merge-pathnames (concatenate (quote string) "src/" ,filename) docs) "#+TITLE: Bad")
              (multiple-value-bind (status errors) (build docs out)
                (cl-weave:expect status :to-be 1)
                (cl-weave:expect (search ,filename errors) :to-be-truthy))))))))

(defmacro keyword-test (keyword)
  `(cl-weave:it ,(format nil "rejects page keyword ~A" keyword)
     (fixture
      (lambda (root docs out)
        (declare (ignore root))
        (init-site docs)
        (file-text (merge-pathnames "src/index.org" docs)
                   (format nil "#+TITLE: Home~%#+~A: value~%" ,keyword))
        (multiple-value-bind (status errors) (build docs out)
          (cl-weave:expect status :to-be 1)
          (cl-weave:expect (search "index.org:2:" errors) :to-be-truthy))))))

(cl-weave:describe "review regressions"
  (filename-test "...org")
  (filename-test "..org")
  (filename-test ".org")
  (filename-test "a#b.org")
  (keyword-test "OPTIONS")
  (keyword-test "AUTHOR")
  (keyword-test "LANGUAGE")
  (keyword-test "ATTR_HTML")
  (keyword-test "MACRO")
  (keyword-test "HTML")
  (cl-weave:it "reports invalid UTF-8 with the source path"
    (fixture
     (lambda (root docs out)
       (declare (ignore root))
       (init-site docs)
       (with-open-file (stream (merge-pathnames "src/index.org" docs) :direction :output
                        :if-exists :supersede :element-type (quote (unsigned-byte 8)))
         (write-byte 255 stream))
       (multiple-value-bind (status errors) (build docs out)
         (cl-weave:expect status :to-be 1)
         (cl-weave:expect (search "index.org:1:" errors) :to-be-truthy)))))
  (cl-weave:it "rejects non-HTTPS repository URLs"
    (fixture
     (lambda (root docs out)
       (declare (ignore root))
       (init-site docs)
       (file-text (merge-pathnames "orgsite.org" docs)
                  (format nil "#+TITLE: Test~%#+DESCRIPTION: Test~%#+SITE_URL: https://example.org/~%#+REPO_URL: javascript:alert(1)~%- [[file:src/index.org][Home]]~%"))
       (multiple-value-bind (status errors) (build docs out)
         (cl-weave:expect status :to-be 1)
         (cl-weave:expect (search "orgsite.org:" errors) :to-be-truthy)))))
  (cl-weave:it "publishes a searchable output directory"
    (fixture
     (lambda (root docs out)
       (declare (ignore root))
       (init-site docs)
       (cl-weave:expect (build docs out) :to-be 0)
       (cl-weave:expect (logand #o777 (sb-posix:stat-mode (sb-posix:stat (namestring out)))) :to-be #o755)))))
