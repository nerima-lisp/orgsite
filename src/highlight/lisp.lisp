(in-package #:orgsite)

(defun highlight-escape (text stream)
  (loop for c across text do
    (case c
      (#\& (write-string "&amp;" stream))
      (#\< (write-string "&lt;" stream))
      (#\> (write-string "&gt;" stream))
      (#\" (write-string "&quot;" stream))
      (otherwise (write-char c stream)))))

(defun highlight-tokenize (source comment-prefix keywords &optional shell-p)
  (with-output-to-string (out)
    (let ((n (length source)) (i 0))
      (labels ((emit (start end class)
                 (when class (format out "<span class=\"tok-~A\">" class))
                 (highlight-escape (subseq source start end) out)
                 (when class (write-string "</span>" out)))
               (word-char-p (c)
                 (or (alphanumericp c) (find c "-_*+!?/:."))))
        (loop while (< i n) do
          (let ((start i) (c (char source i)))
            (cond
              ((and (char= c comment-prefix) (or (not shell-p) (zerop i) (find (char source (1- i)) (quote (#\Space #\Tab #\Newline #\Return #\; #\| #\& #\( #\) #\< #\>)))))
               (setf i (or (position #\Newline source :start i) n))
               (emit start i "comment"))
              ((or (char= c #\") (and (char= comment-prefix #\#) (char= c (code-char 39))))
               (incf i)
               (loop while (< i n) do
                 (let ((next (char source i)))
                   (incf i)
                   (cond ((and (char= next #\\) (char= c #\")) (when (< i n) (incf i)))
                         ((char= next c) (return)))))
               (emit start i "string"))
              ((word-char-p c)
               (incf i)
               (loop while (and (< i n) (word-char-p (char source i))) do (incf i))
               (let ((token (subseq source start i)))
                 (emit start i (cond ((member token keywords :test #'string-equal) "keyword")
                                     ((and (> (length token) 1) (char= (char token 0) #\:)) "special")
                                     (t nil)))))
              (t (incf i) (emit start i nil)))))))))

(defun highlight-lisp (source)
  (highlight-tokenize source #\; '("defun" "defmacro" "defclass" "defmethod" "defstruct"
                                   "lambda" "let" "let*" "if" "cond" "loop" "progn" "quote")))
