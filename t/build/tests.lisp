(defpackage #:orgsite-build-test (:use #:cl))
(in-package #:orgsite-build-test)

(defparameter *test-root* (asdf:system-source-directory "orgsite"))

(defun file-text (path text)
  (ensure-directories-exist path)
  (with-open-file (out path :direction :output :if-exists :supersede :external-format :utf-8)
    (write-string text out)))

(defun fixture-text (name)
  (uiop:read-file-string (merge-pathnames (concatenate (quote string) "t/build/fixtures/" name ".org") *test-root*)))

(defun fixture (function)
  (let* ((root (uiop:ensure-directory-pathname (sb-posix:mkdtemp "/tmp/orgsite-test-XXXXXX")))
         (docs (merge-pathnames "docs/" root))
         (out (merge-pathnames "out/" root)))
    (unwind-protect (funcall function root docs out)
      (uiop:delete-directory-tree root :validate t))))

(defun config (nav &optional (extra ""))
  (format nil "#+TITLE: Test~%#+DESCRIPTION: Description~%#+SITE_URL: https://example.org/~%#+REPO_URL: https://example.org/repo~%~A~%~A~%" extra nav))

(defun init-site (docs &optional (nav "- [[file:src/index.org][Home]]"))
  (file-text (merge-pathnames "orgsite.org" docs) (config nav))
  (file-text (merge-pathnames "src/index.org" docs) (format nil "#+TITLE: Home~%~%Welcome.~%")))

(defun build (docs out)
  (let ((errors (make-string-output-stream)))
    (values (cl-cli:run-app (orgsite::app)
                            :argv (list "orgsite" "build" (namestring docs) (namestring out))
                            :stderr errors)
            (get-output-stream-string errors))))

(defun hrefs (html)
  (loop with start = 0
        for begin = (search "href=\"" html :start2 start)
        while begin
        for value-start = (+ begin 6)
        for end = (position #\" html :start value-start)
        while end
        collect (subseq html value-start end)
        do (setf start (1+ end))))

(defun href-resolves-p (root html-file href)
  (let* ((hash (position #\# href))
         (path (if hash (subseq href 0 hash) href))
         (fragment (and hash (subseq href (1+ hash))))
         (target (if (zerop (length path)) html-file
                     (let* ((absolute (and (plusp (length path)) (char= (char path 0) #\/)))
                            (relative (if absolute (subseq path 1) path)))
                       (merge-pathnames (if (uiop:string-suffix-p path "/")
                                            (concatenate 'string relative "index.html") relative)
                                        (if absolute root html-file))))))
    (and (not (find #\* path)) (probe-file target)
         (uiop:string-prefix-p (namestring (truename root)) (namestring (truename target)))
         (or (null fragment) (zerop (length fragment))
             (search (format nil "id=\"~A\"" fragment) (uiop:read-file-string target))))))


(defun links-resolve-p (root)
  (let ((files (remove-if-not (lambda (path) (uiop:string-suffix-p (namestring path) ".html"))
                              (orgsite::recursive-files root))))
    (and files
         (every (lambda (file)
                  (every (lambda (href)
                           (or (uiop:string-prefix-p "https://" href)
                               (href-resolves-p root file href)))
                         (hrefs (uiop:read-file-string file))))
                files))))

(defun file-octets (path)
  (with-open-file (input path :element-type (quote (unsigned-byte 8)))
    (let ((bytes (make-array (file-length input) :element-type (quote (unsigned-byte 8)))))
      (assert (= (length bytes) (read-sequence bytes input)))
      bytes)))

(defun output-files (root)
  (sort (mapcar (lambda (path) (enough-namestring path root)) (orgsite::recursive-files root)) (function string<)))

(cl-weave:describe "orgsite build"
  (cl-weave:it "retains the serve placeholder"
    (let ((errors (make-string-output-stream)))
      (cl-weave:expect (cl-cli:run-app (orgsite::app) :argv (list "orgsite" "serve" "docs") :stderr errors) :to-be 1)
      (cl-weave:expect (search "not implemented" (get-output-stream-string errors)) :to-be-truthy)))

  (cl-weave:it "builds pages with relative heading links and unique ids"
    (fixture
     (lambda (root docs out)
       (declare (ignore root))
       (init-site docs (format nil "- [[file:src/index.org][Home]]~%- [[file:src/guide/handlers.org][Handlers]]~%- [[file:src/reference/api.org][API]]"))
       (file-text (merge-pathnames "src/guide/handlers.org" docs)
                  (format nil "#+TITLE: Handlers~%[[file:../reference/api.org::*parse]]~%"))
       (file-text (merge-pathnames "src/reference/api.org" docs)
                  (format nil "#+TITLE: API~%* parse~%* Example~%* Example~%"))
       (multiple-value-bind (status errors) (build docs out)
         (cl-weave:expect status :to-be 0)
         (cl-weave:expect errors :to-equal "")
         (let ((handler (uiop:read-file-string (merge-pathnames "guide/handlers/index.html" out)))
               (api (uiop:read-file-string (merge-pathnames "reference/api/index.html" out))))
           (cl-weave:expect (search "href=\"../../reference/api/#parse\"" handler) :to-be-truthy)
           (cl-weave:expect (search "id=\"example_1\"" api) :to-be-truthy)
           (cl-weave:expect (links-resolve-p out) :to-be-truthy))))))

  (cl-weave:it "keeps nav order and neighboring pages"
    (fixture
     (lambda (root docs out)
       (declare (ignore root out))
       (init-site docs (format nil "- [[file:src/index.org][Home]]~%- Guide~%  - [[file:src/a.org][A]]~%  - [[file:src/b.org][B]]"))
       (file-text (merge-pathnames "src/a.org" docs) (format nil "#+TITLE: A~%"))
       (file-text (merge-pathnames "src/b.org" docs) (format nil "#+TITLE: B~%"))
       (let* ((orgsite::*build-errors* nil)
              (site (orgsite::build-site-model docs))
              (pages (orgsite::site-pages site)))
         (cl-weave:expect orgsite::*build-errors* :to-be-falsy)
         (cl-weave:expect (mapcar #'orgsite::page-title pages) :to-equal '("Home" "A" "B"))
         (cl-weave:expect (eq (orgsite::page-prev (second pages)) (first pages)) :to-be-truthy)
         (cl-weave:expect (eq (orgsite::page-next (second pages)) (third pages)) :to-be-truthy)
         (cl-weave:expect (orgsite::page-section (second pages)) :to-equal "Guide")
         (cl-weave:expect (orgsite::page-breadcrumbs (second pages)) :to-equal '(("Home" . "")))))))

  (cl-weave:it "reserves title and explicit ids before allocating slugs"
    (fixture
     (lambda (root docs out)
       (declare (ignore root))
       (init-site docs)
       (file-text (merge-pathnames "src/index.org" docs)
                  (format nil "#+TITLE: Example~%* Example~%* Intro~%* Named~%:PROPERTIES:~%:CUSTOM_ID: intro~%:END:~%* A [[https://example.org][Link]] and ~~code~~~%"))
       (cl-weave:expect (build docs out) :to-be 0)
       (let ((html (uiop:read-file-string (merge-pathnames "index.html" out))))
         (dolist (id '("example_1" "intro_1" "intro" "a-link-and-code"))
           (cl-weave:expect (search (format nil "id=\"~A\"" id) html) :to-be-truthy))))))

  (cl-weave:it "reports every unresolved link and preserves an existing output"
    (fixture
     (lambda (root docs out)
       (declare (ignore root))
       (init-site docs)
       (file-text (merge-pathnames "src/index.org" docs)
                  (fixture-text "unresolved"))
       (file-text (merge-pathnames "marker" out) "preserved")
       (multiple-value-bind (status errors) (build docs out)
         (cl-weave:expect status :to-be 1)
         (cl-weave:expect (search "index.org:2:" errors) :to-be-truthy)
         (cl-weave:expect (search "index.org:3:" errors) :to-be-truthy)
         (cl-weave:expect (length (remove-if-not (lambda (c) (char= c #\Newline)) errors)) :to-be 2)
         (cl-weave:expect (uiop:read-file-string (merge-pathnames "marker" out)) :to-equal "preserved")))))

  (cl-weave:it "rejects each invalid fixture"
    (dolist (case '(:unlisted :missing-nav :duplicate-nav :missing-title :missing-keyword
                    :unknown-keyword :unknown-block :bad-url :deep-heading :unclosed-drawer))
      (fixture
       (lambda (root docs out)
         (declare (ignore root))
         (init-site docs)
         (ecase case
           (:unlisted (file-text (merge-pathnames "src/extra.org" docs) (format nil "#+TITLE: Extra~%")))
           (:missing-nav (file-text (merge-pathnames "orgsite.org" docs)
                                    (config (format nil "- [[file:src/index.org][Home]]~%- [[file:src/missing.org][Missing]]"))))
           (:duplicate-nav (file-text (merge-pathnames "orgsite.org" docs)
                                      (config (format nil "- [[file:src/index.org][Home]]~%- [[file:src/index.org][Again]]"))))
           (:missing-title (file-text (merge-pathnames "src/index.org" docs) (fixture-text "missing-title")))
           (:missing-keyword (file-text (merge-pathnames "orgsite.org" docs)
                                        (format nil "#+TITLE: Test~%#+SITE_URL: https://example.org/~%#+REPO_URL: https://example.org/~%- [[file:src/index.org][Home]]~%")))
           (:unknown-keyword (file-text (merge-pathnames "orgsite.org" docs) (config "- [[file:src/index.org][Home]]" "#+SITE_URLL: typo")))
           (:unknown-block (file-text (merge-pathnames "src/index.org" docs) (fixture-text "unknown-block")))
           (:bad-url (file-text (merge-pathnames "orgsite.org" docs)
                                (format nil "#+TITLE: Test~%#+DESCRIPTION: X~%#+SITE_URL: http://example.org~%#+REPO_URL: https://example.org/~%- [[file:src/index.org][Home]]~%")))
           (:deep-heading (file-text (merge-pathnames "src/index.org" docs) (fixture-text "deep-heading")))
           (:unclosed-drawer (file-text (merge-pathnames "src/index.org" docs) (fixture-text "unclosed-drawer"))))
         (multiple-value-bind (status errors) (build docs out)
           (cl-weave:expect status :to-be 1)
           (cl-weave:expect (search (ecase case
                                      (:unlisted "extra.org:1:")
                                      ((:missing-nav :duplicate-nav) "orgsite.org:7:")
                                      ((:missing-title) "index.org:1:")
                                      ((:missing-keyword :bad-url) "orgsite.org:1:")
                                      (:unknown-keyword "orgsite.org:5:")
                                      ((:unknown-block :deep-heading) "index.org:2:")
                                      (:unclosed-drawer "index.org:3:")) errors) :to-be-truthy)
           (cl-weave:expect (count #\Newline errors) :to-be 1)
           (cl-weave:expect (probe-file (merge-pathnames "index.html" out)) :to-be-falsy))))))

  (cl-weave:it "increments existing numeric suffixes"
    (let ((used (make-hash-table :test (function equal))))
      (cl-weave:expect (mapcar (lambda (slug) (orgsite::unique-slug slug used))
                                (list "foo" "foo" "foo_1" "" ""))
                       :to-equal (list "foo" "foo_1" "foo_2" "_1" "_2"))))

  (cl-weave:it "checks the slug reference corpus"
    (let ((count 0))
      (with-open-file (input (merge-pathnames "t/fixtures/slug-corpus.tsv" *test-root*) :external-format :utf-8)
        (loop for line = (read-line input nil) while line do
          (let ((separator (position #\Tab line)))
            (cl-weave:expect separator :to-be-truthy)
            (cl-weave:expect (orgsite::slugify (subseq line 0 separator)) :to-equal (subseq line (1+ separator)))
            (incf count))))
      (format t "~D slug corpus cases~%" count)
      (cl-weave:expect count :to-be 3692)))

  (cl-weave:it "rejects the simplest broken href"
    (fixture
     (lambda (root docs out)
       (declare (ignore root docs))
       (file-text (merge-pathnames "index.html" out) "<a href=\"*Nope\">broken</a>")
       (progn (cl-weave:expect (links-resolve-p out) :to-be-falsy) (file-text (merge-pathnames "index.html" out) "<a href=\"/missing/\">broken</a>") (cl-weave:expect (links-resolve-p out) :to-be-falsy) (file-text (merge-pathnames "index.html" out) "<a href=\"/\">home</a>") (cl-weave:expect (links-resolve-p out) :to-be-truthy)))))

  (cl-weave:it "builds identical output bytes twice"
    (fixture
     (lambda (root docs out)
       (init-site docs)
       (file-text (merge-pathnames "src/index.org" docs) (format nil "#+TITLE: Home~%* Resource Limits~%Content.~%"))
       (let ((other (merge-pathnames "other/" root)))
         (cl-weave:expect (build docs out) :to-be 0)
         (cl-weave:expect (build docs other) :to-be 0)
         (let ((files (output-files out)))
           (cl-weave:expect files :to-equal (output-files other))
           (cl-weave:expect (plusp (length files)) :to-be-truthy)
           (dolist (file files)
             (cl-weave:expect (equalp (file-octets (merge-pathnames file out))
                                      (file-octets (merge-pathnames file other))) :to-be-truthy)))))))

  (cl-weave:it "copies only the permitted favicon"
    (fixture
     (lambda (root docs out)
       (declare (ignore root))
       (init-site docs)
       (file-text (merge-pathnames "src/assets/favicon.svg" docs) "<svg></svg>")
       (file-text (merge-pathnames "src/index.org" docs)
                  (format nil "#+TITLE: Home~%[[file:assets/favicon.svg][icon]]~%"))
       (cl-weave:expect (build docs out) :to-be 0)
       (cl-weave:expect (search "href=\"assets/favicon.svg\""
                                (uiop:read-file-string (merge-pathnames "index.html" out))) :to-be-truthy)
       (cl-weave:expect (uiop:read-file-string (merge-pathnames "assets/favicon.svg" out)) :to-equal "<svg></svg>")
       (file-text (merge-pathnames "src/assets/extra.css" docs) "body {}")
       (cl-weave:expect (build docs out) :to-be 1))))

  (cl-weave:it "reports invalid command arguments"
    (let ((errors (make-string-output-stream)))
      (cl-weave:expect (cl-cli:run-app (orgsite::app) :argv (list "orgsite" "build")
                                       :stderr errors :usage-exit-code 2) :to-be 2)))

  (cl-weave:it "resolves custom ids and target anchors across pages"
    (fixture
     (lambda (root docs out)
       (declare (ignore root))
       (init-site docs (format nil "- [[file:src/index.org][Home]]~%- [[file:src/other.org][Other]]"))
       (file-text (merge-pathnames "src/index.org" docs)
                  (format nil "#+TITLE: Home~%[[file:other.org::#stable][custom]]~%[[file:other.org::<<anchor>>][target]]~%"))
       (file-text (merge-pathnames "src/other.org" docs)
                  (format nil "#+TITLE: Other~%* Head~%:PROPERTIES:~%:CUSTOM_ID: stable~%:END:~%<<anchor>>~%"))
       (cl-weave:expect (build docs out) :to-be 0)
       (cl-weave:expect (links-resolve-p out) :to-be-truthy))))

  (cl-weave:it-property "all generated internal hrefs resolve"
      ((pages (cl-weave:gen-integer :min 1 :max 5))
       (headings (cl-weave:gen-integer :min 1 :max 4))
       (edges (cl-weave:gen-list (cl-weave:gen-tuple (cl-weave:gen-integer :min 0 :max 4)
                                                     (cl-weave:gen-integer :min 0 :max 4)
                                                     (cl-weave:gen-integer :min 0 :max 3))
                                 :min-length 0 :max-length 10)))
    (fixture
     (lambda (root docs out)
       (declare (ignore root))
       (let ((nav (with-output-to-string (stream)
                    (format stream "- [[file:src/index.org][Home]]~%")
                    (loop for i from 1 below pages do
                      (format stream "- [[file:src/p~D.org][Page ~D]]~%" i i)))))
         (init-site docs nav)
         (loop for i below pages
               for file = (if (zerop i) "index.org" (format nil "p~D.org" i))
               do (file-text
                   (merge-pathnames (concatenate 'string "src/" file) docs)
                   (with-output-to-string (stream)
                     (format stream "#+TITLE: Page ~D~%" i)
                     (loop for h below headings do (format stream "* Heading ~D-~D~%" i h))
                     (dolist (edge edges)
                       (when (= (mod (first edge) pages) i)
                         (let ((target (mod (second edge) pages)))
                           (format stream "[[file:~A::*Heading ~D-~D][link]]~%"
                                   (if (zerop target) "index.org" (format nil "p~D.org" target))
                                   target (mod (third edge) headings))))))))
         (multiple-value-bind (status errors) (build docs out)
           (cl-weave:expect status :to-be 0)
           (cl-weave:expect errors :to-equal "")
           (cl-weave:expect (links-resolve-p out) :to-be-truthy)))))))
