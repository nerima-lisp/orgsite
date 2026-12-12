(in-package #:orgsite)

(defun render-page-document (site page)
  (declare (ignore site))
  (page-body-html page))

(defun render-404-document (site) (declare (ignore site)) "")
(defun render-sitemap (site) (declare (ignore site)) "")
(defun render-llms-txt (site) (declare (ignore site)) "")
(defun render-search-index (site) (declare (ignore site)) "")
(defun theme-assets () nil)
(defun highlight-code (language source) (declare (ignore language source)) nil)
