(in-package #:orgsite)

(defun html-text (html)
  (let ((source (or html "")))
    (with-output-to-string (out)
      (let ((inside nil)
            (i 0)
            (n (length source)))
        (loop while (< i n)
              do (let ((c (char source i)))
                   (cond
                     ((char= c #\<)
                      (setf inside t)
                      (incf i))
                     ((char= c #\>)
                      (setf inside nil)
                      (write-char #\Space out)
                      (incf i))
                     (inside (incf i))
                     ((char= c #\&)
                      (let* ((end (position #\; source :start (1+ i)))
                             (entity (and end (subseq source (1+ i) end)))
                             (decoded
                              (and entity
                                   (cond
                                     ((string= entity "amp") #\&)
                                     ((string= entity "lt") #\<)
                                     ((string= entity "gt") #\>)
                                     ((string= entity "quot") #\")
                                     ((string= entity "apos") (code-char 39))
                                     ((string= entity "nbsp") #\Space)
                                     ((and (> (length entity) 1)
                                           (char= (char entity 0) #\#))
                                      (let* ((hex
                                              (and (> (length entity) 2)
                                                   (find (char entity 1) "xX")))
                                             (start
                                              (if hex
                                                  2
                                                  1))
                                             (base
                                              (if hex
                                                  16
                                                  10)))
                                        (when
                                            (and (< start (length entity))
                                                 (every
                                                  (lambda (digit)
                                                    (digit-char-p digit base))
                                                  (subseq entity start)))
                                          (let ((number
                                                 (parse-integer entity
                                                                :start
                                                                start
                                                                :radix
                                                                base)))
                                            (when (< number char-code-limit)
                                              (code-char number))))))))))
                        (if decoded
                            (progn
                              (write-char decoded out)
                              (setf i (1+ end)))
                            (progn
                              (write-char c out)
                              (incf i)))))
                     (t
                      (write-char c out)
                      (incf i)))))))))

(defun page-description-text (page)
  (or (page-description page)
      (let* ((html (or (page-body-html page) ""))
             (start (loop for position = (search "<p" html :start2 0 :test (function char-equal)) then (search "<p" html :start2 (+ position 2) :test (function char-equal)) while position when (and (< (+ position 2) (length html)) (find (char html (+ position 2)) (quote (#\> #\Space #\Tab #\Newline #\Return)))) return position))
             (open (and start (position #\> html :start start)))
             (end
              (and open (search "</p>" html :start2 open :test #'char-equal)))
             (text
              (string-trim '(#\Space #\Newline #\Tab #\Return)
                           (html-text
                            (if end
                                (subseq html (1+ open) end)
                                "")))))
        (if (<= (length text) 160)
            text
            (let ((sentence-end
                   (loop for i from 0 below 160
                         when (and (find (char text i) ".!?")
                                   (or (= (1+ i) (length text))
                                       (find (char text (1+ i))
                                             (quote
                                              (#\Space #\Tab #\Newline #\Return)))))
                         maximize (1+ i))))
              (if (plusp sentence-end)
                  (subseq text 0 sentence-end)
                  (let ((cut
                         (or (position #\Space text :end 159 :from-end t) 159)))
                    (concatenate (quote string) (subseq text 0 cut) "…"))))))))

(defun json-string (text)
  (with-output-to-string (out)
    (write-char #\" out)
    (loop for c across (or text "")
          do (case c
               (#\" (write-string "\\\"" out))
               (#\\ (write-string "\\\\" out))
               (#\Newline (write-string "\\n" out))
               (#\Return (write-string "\\r" out))
               (#\Tab (write-string "\\t" out))
               (#\< (write-string "\\u003c" out))
               (otherwise
                (if (< (char-code c) 32)
                    (format out "\\u~4,'0X" (char-code c))
                    (write-char c out)))))
    (write-char #\" out)))

(defun canonical-url (site page)
  (concatenate 'string (site-site-url site) (page-url-path page)))

(defun render-sitemap (site)
  (with-output-to-string (out)
    (write-string
     "<?xml version=\"1.0\" encoding=\"UTF-8\"?><urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">"
     out)
    (dolist (page (site-pages site))
      (write-string "<url><loc>" out)
      (highlight-escape (canonical-url site page) out)
      (write-string "</loc></url>" out))
    (write-string "</urlset>" out)))

(defun render-llms-txt (site)
  (with-output-to-string (out)
    (format out "# ~A~%~%> ~A~%" (site-title site) (site-description site))
    (labels ((emit (item)
               (if (nav-item-page item)
                   (let ((page (nav-item-page item)))
                     (format out
                             "- [~A](~Aindex.org)~%"
                             (nav-item-title item)
                             (canonical-url site page)))
                   (progn
                     (format out "~%## ~A~%~%" (nav-item-title item))
                     (mapc #'emit (nav-item-children item))))))
      (mapc #'emit (site-nav site)))))
