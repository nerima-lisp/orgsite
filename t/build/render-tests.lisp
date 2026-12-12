(in-package #:orgsite-build-test)

(cl-weave:describe "orgsite body rendering"
  (cl-weave:it "renders admonitions and language classes"
    (let* ((document (org-kit:parse-org (format nil "#+begin_note Custom~%Text~%#+end_note~%#+begin_src lisp~%(+ 1 2)~%#+end_src~%")))
           (record (orgsite::make-source-record :document document :ids (make-hash-table)))
           (html (orgsite::render-body record)))
      (cl-weave:expect (search "<aside class=\"admonition note\">" html) :to-be-truthy)
      (cl-weave:expect (search "admonition-title\">Custom" html) :to-be-truthy)
      (progn (cl-weave:expect (search "<code class=\"language-lisp\">" html) :to-be-truthy) (cl-weave:expect (search "class=\"code-header\"" html) :to-be-truthy) (cl-weave:expect (search "class=\"copy\" type=\"button\" hidden" html) :to-be-truthy) (cl-weave:expect (search "tok-" html) :to-be-truthy)))))
