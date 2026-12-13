(in-package #:orgsite-build-test)

(cl-weave:describe "docs directory paths"
  (cl-weave:it "builds equivalent directory spellings into identical output"
    (fixture
     (lambda (root docs out)
       (declare (ignore out))
       (init-site docs)
       (let ((cwd (uiop:getcwd)) (reference nil) (index 0))
         (unwind-protect
              (progn
                (uiop:chdir root)
                (dolist (path (list "docs" "docs/" (namestring docs) "./docs" (concatenate (quote string) (namestring docs) ".") (concatenate (quote string) (namestring docs) "../docs")))
                  (let ((destination (merge-pathnames (format nil "output-~D/" (incf index)) root)))
                    (multiple-value-bind (status errors) (build path destination)
                      (unless (zerop status) (error "~A: ~A" path errors))
                      (let ((files (mapcar (lambda (name) (cons name (file-octets (merge-pathnames name destination)))) (output-files destination))))
                        (if reference (cl-weave:expect (equalp reference files) :to-be-truthy) (setf reference files))))))
                (uiop:chdir docs)
                (let ((destination (merge-pathnames "dot-output/" root)))
                  (multiple-value-bind (status errors) (build "." destination)
                    (unless (zerop status) (error ".: ~A" errors))
                    (cl-weave:expect (equalp reference (mapcar (lambda (name) (cons name (file-octets (merge-pathnames name destination)))) (output-files destination))) :to-be-truthy))))
           (uiop:chdir cwd))))))
  (cl-weave:it "rejects a source symlink after normalization"
    (fixture
     (lambda (root docs out)
       (init-site docs)
       (let ((outside (merge-pathnames "outside.org" root)) (link (merge-pathnames "src/escape.org" docs)))
         (file-text outside "#+TITLE: Outside")
         (sb-posix:symlink (namestring outside) (namestring link))
         (multiple-value-bind (status errors) (build (concatenate (quote string) (namestring docs) "../docs/.") out)
           (cl-weave:expect status :to-be 1)
           (cl-weave:expect (search "Not a regular file" errors) :to-be-truthy))))))
  (cl-weave:it "rejects output within docs after normalizing dot paths"
    (fixture
     (lambda (root docs out)
       (declare (ignore out))
       (init-site docs)
       (let ((cwd (uiop:getcwd))
             (before (mapcar (lambda (name) (cons name (file-octets (merge-pathnames name docs)))) (output-files docs))))
         (unwind-protect
              (progn
                (uiop:chdir docs)
                (dolist (output (list "." "./src"))
                  (multiple-value-bind (status errors) (build "." output)
                    (cl-weave:expect status :to-be 1)
                    (cl-weave:expect (search "Unsafe output directory" errors) :to-be-truthy)))
                (uiop:chdir root)
                (multiple-value-bind (status errors) (build "docs" "docs")
                  (cl-weave:expect status :to-be 1)
                  (cl-weave:expect (search "Unsafe output directory" errors) :to-be-truthy))
                (cl-weave:expect (equalp before (mapcar (lambda (name) (cons name (file-octets (merge-pathnames name docs)))) (output-files docs))) :to-be-truthy))
           (uiop:chdir cwd)))))))
