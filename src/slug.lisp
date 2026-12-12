(in-package #:orgsite)

(defun slugify (text)
  (let* ((normalized (sb-unicode:normalize-string text :nfkd))
         (filtered (remove-if-not
                    (lambda (c)
                      (or (and (char<= #\a c #\z))
                          (and (char<= #\A c #\Z))
                          (and (char<= #\0 c #\9))
                          (find c (list #\_ #\- #\Space #\Tab #\Newline #\Return #\Page (code-char 11)))))
                    normalized))
         (trimmed (string-trim (list #\Space #\Tab #\Newline #\Return #\Page (code-char 11)) filtered)))
    (with-output-to-string (out)
      (let ((separator nil))
        (loop for c across trimmed do
          (if (or (char= c #\-) (find c (list #\Space #\Tab #\Newline #\Return #\Page (code-char 11))))
              (setf separator t)
              (progn
                (when separator (write-char #\- out))
                (setf separator nil)
                (write-char (char-downcase c) out))))
        (when separator (write-char #\- out))))))

(defun unique-slug (slug used)
  (let ((candidate slug))
    (loop while (or (zerop (length candidate)) (gethash candidate used)) do
      (let* ((underscore (position #\_ candidate :from-end t))
             (digits (and underscore (subseq candidate (1+ underscore)))))
        (setf candidate
              (if (and digits (plusp (length digits))
                       (every (lambda (c) (char<= #\0 c #\9)) digits))
                  (format nil "~A_~D" (subseq candidate 0 underscore) (1+ (parse-integer digits)))
                  (concatenate (quote string) candidate "_1")))))
    (setf (gethash candidate used) t)
    candidate))

(defun japanese-text-p (text)
  (some (lambda (character)
          (let ((code (char-code character)))
            (or (<= #x3040 code #x30ff)
                (<= #x3400 code #x9fff)
                (<= #xf900 code #xfaff)
                (<= #x20000 code #x323af))))
        text))
