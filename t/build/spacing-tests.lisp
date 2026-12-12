(in-package #:orgsite-build-test)

(defmacro spacing-case (name source expected)
  `(cl-weave:it ,name
     (fixture
      (lambda (root docs out)
        (declare (ignore root))
        (init-site docs)
        (file-text (merge-pathnames "src/index.org" docs)
                   (format nil "#+TITLE: Home~%~A~%" ,source))
        (cl-weave:expect (build docs out) :to-be 0)
        (let* ((orgsite::*build-errors* nil)
               (site (orgsite::build-site-model docs))
               (body (orgsite::page-body-html (first (orgsite::site-pages site)))))
          (cl-weave:expect orgsite::*build-errors* :to-be-falsy)
          (cl-weave:expect (search ,expected body) :to-be-truthy))))))

(cl-weave:describe "subscript whitespace"
  (spacing-case "keeps a space in table cells" "| x_y z |" "x_y z")
  (spacing-case "keeps a space in link descriptions" "[[https://example.org][days_from_civil foo]]" "days_from_civil foo")
  (spacing-case "keeps a space in bold text" "*days_from_civil foo*" "days_from_civil foo"))
