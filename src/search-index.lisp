(in-package #:orgsite)

(defun render-search-index (site)
  (with-output-to-string (out)
    (write-char #\[ out)
    (let ((first t))
      (dolist (page (site-pages site))
        (let ((body (or (page-body-html page) ""))
              (position 0))
          (labels ((entry (title url text)
                     (unless first
                       (write-char #\, out))
                     (setf first nil)
                     (format out
                             "{\"title\":~A,\"url\":~A,\"text\":~A}"
                             (json-string title)
                             (json-string url)
                             (json-string (html-text text)))))
            (let ((sections
                   (remove-if-not
                    (lambda (h)
                      (= 2 (heading-level h)))
                    (page-headings page))))
              (if (null sections)
                  (entry (page-title page) (page-url-path page) body)
                  (progn
                    (let* ((marker
                            (format nil
                                    "id=\"~A\""
                                    (escape-html (heading-id (first sections)))))
                           (id-start (search marker body))
                           (start (if id-start (or (search "<h2" body :end2 id-start :from-end t :test #'char-equal) 0) 0))
                           (intro (subseq body 0 start)))
                      (when
                          (plusp
                           (length
                            (string-trim
                             (quote (#\Space #\Tab #\Newline #\Return))
                             (html-text intro))))
                        (entry (page-title page) (page-url-path page) intro)))
                    (loop for rest on sections
                          for heading = (first rest)
                          do (let* ((marker
                                     (format nil
                                             "id=\"~A\""
                                             (escape-html (heading-id heading))))
                                    (id-start (search marker body :start2 position))
                                    (start (if id-start (1+ (position #\> body :start id-start)) position))
                                    (next (second rest))
                                    (next-id
                                     (and next
                                          (search
                                           (format nil
                                                   "id=\"~A\""
                                                   (escape-html (heading-id next)))
                                           body
                                           :start2
                                           start)))
                                    (end (and next-id (search "<h2" body :end2 next-id :from-end t :test #'char-equal))))
                               (entry
                                (format nil
                                        "~A - ~A"
                                        (page-title page)
                                        (heading-text heading))
                                (format nil
                                        "~A#~A"
                                        (page-url-path page)
                                        (heading-id heading))
                                (subseq body start end))
                               (setf position (or end (length body))))))))))))
    (write-char #\] out)))

