(in-package #:orgsite-build-test)

(cl-weave:describe "source blocks in lists"
  (cl-weave:it "builds indented source blocks without list indentation"
    (fixture
     (lambda (root docs out)
       (declare (ignore root))
       (init-site docs)
       (file-text (merge-pathnames "src/index.org" docs)
                  (format nil "#+TITLE: Home~%~%1. First:~%~%   #+begin_src sh~%   echo ordered~%     nested~%   #+end_src~%~%- Second:~%~%  #+begin_src sh~%  echo unordered~%    nested~%  #+end_src~%"))
       (cl-weave:expect (build docs out) :to-be 0)
       (let ((html (uiop:read-file-string (merge-pathnames "index.html" out))))
         (cl-weave:expect (search "<pre class=\"src src-sh\">" html) :to-be-truthy)
         (cl-weave:expect (search (format nil "<code class=\"language-sh\"><span class=\"tok-plain\">echo ordered~%  nested~%</span></code>") html) :to-be-truthy)
         (cl-weave:expect (search (format nil "<code class=\"language-sh\"><span class=\"tok-plain\">echo unordered~%  nested~%</span></code>") html) :to-be-truthy)
         (cl-weave:expect (search "<p>#+begin_src" html) :to-be-falsy)
         (cl-weave:expect (search "#+begin_src" html) :to-be-falsy))))))

(cl-weave:describe "subscript export"
  (cl-weave:it "preserves underscores in headings, contents, and ids"
    (fixture
     (lambda (root docs out)
       (declare (ignore root))
       (init-site docs)
       (file-text (merge-pathnames "src/index.org" docs)
                  (format nil "#+TITLE: Home~%* Date math: Howard Hinnant's days_from_civil / civil_from_days~%snake_case~%"))
       (cl-weave:expect (build docs out) :to-be 0)
       (let ((html (uiop:read-file-string (merge-pathnames "index.html" out))))
         (cl-weave:expect (search "id=\"date-math-howard-hinnants-days_from_civil-civil_from_days\"" html) :to-be-truthy)
         (let ((first (search "days_from_civil / civil_from_days" html)))
           (cl-weave:expect first :to-be-truthy)
           (cl-weave:expect (and first (search "days_from_civil / civil_from_days" html :start2 (1+ first))) :to-be-truthy))
         (cl-weave:expect (search "snake_case" html) :to-be-truthy)
         (cl-weave:expect (search "<sub>" html) :to-be-falsy)))))
  (cl-weave:it "renders braced subscripts and superscripts"
    (fixture
     (lambda (root docs out)
       (declare (ignore root))
       (init-site docs)
       (file-text (merge-pathnames "src/index.org" docs)
                  (format nil "#+TITLE: Home~%* Heading~%a_{b} x^{2}~%"))
       (cl-weave:expect (build docs out) :to-be 0)
       (let ((html (uiop:read-file-string (merge-pathnames "index.html" out))))
         (cl-weave:expect (search "a<sub>b</sub>" html) :to-be-truthy)
         (cl-weave:expect (search "x<sup>2</sup>" html) :to-be-truthy))))))
