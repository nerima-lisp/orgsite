(in-package #:orgsite)

(defstruct heading level id text)
(defstruct page source-path url-path title description headings body-html org-source section prev next breadcrumbs)
(defstruct nav-item title page children)
(defstruct site title description site-url repo-url nav pages favicon)
