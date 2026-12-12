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
                      (let* ((start (position #\< source :end i :from-end t))
                             (tag (and start (string-left-trim "/ " (subseq source (1+ start) i))))
                             (name (and tag (subseq tag 0 (position-if (lambda (ch) (find ch '(#\Space #\Tab #\Newline #\/))) tag)))))
                        (when (and name (member name '("p" "div" "aside" "pre" "li" "h1" "h2" "h3" "h4" "h5" "h6" "br" "tr" "td" "th" "blockquote" "ul" "ol") :test #'string-equal))
                          (write-char #\Space out)))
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


(defun page-description-text (page &optional site)
  (or (page-description page)
      (let* ((html (or (page-body-html page) ""))
             (start (loop with cursor = 0 with aside-depth = 0
                          for tag = (position #\< html :start cursor)
                          while tag
                          for close = (position #\> html :start tag)
                          while close
                          for name = (string-downcase (subseq html (1+ tag) close))
                          do (setf cursor (1+ close))
                          when (and (>= (length name) 5) (string= name "aside" :end1 5)) do (incf aside-depth)
                          when (and (>= (length name) 6) (string= name "/aside" :end1 6)) do (decf aside-depth)
                          when (and (zerop aside-depth) (plusp (length name)) (char= (char name 0) #\p)
                                    (or (= (length name) 1) (find (char name 1) '(#\Space #\Tab #\Newline #\Return))))
                            return tag))
             (open (and start (position #\> html :start start)))
             (end
              (and open (search "</p>" html :start2 open :test #'char-equal)))
             (text
              (string-trim '(#\Space #\Newline #\Tab #\Return)
                           (html-text
                            (if end
                                (subseq html (1+ open) end)
                                "")))))
        (if (zerop (length text))
            (or (and site (site-description site)) "")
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
)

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
  (labels ((escape-text (text)
             (with-output-to-string (out)
               (loop for c across (or text "")
                     do (cond ((find c '(#\Newline #\Return)) (write-char #\Space out))
                              ((find c "\\`*_{}[]()#+-.!<>|") (write-char #\\ out) (write-char c out))
                              (t (write-char c out))))))
           (escape-url (url)
             (with-output-to-string (out)
               (loop for c across url
                     do (case c
                          (#\( (write-string "%28" out))
                          (#\) (write-string "%29" out))
                          (#\\ (write-string "%5C" out))
                          (#\Space (write-string "%20" out))
                          (otherwise (write-char c out)))))))
    (with-output-to-string (out)
      (format out "# ~A~%~%> ~A~%" (escape-text (site-title site)) (escape-text (site-description site)))
      (labels ((emit (item)
                 (if (nav-item-page item)
                     (format out "- [~A](~Aindex.org)~%" (escape-text (nav-item-title item))
                             (escape-url (canonical-url site (nav-item-page item))))
                     (progn
                       (format out "~%## ~A~%~%" (escape-text (nav-item-title item)))
                       (mapc #'emit (nav-item-children item))))))
        (mapc #'emit (site-nav site))))))
