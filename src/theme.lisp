(in-package #:orgsite)

(defun escape-html (text)
  (with-output-to-string (out)
    (highlight-escape (or text "") out)))

(defun site-root-prefix (page)
  (with-output-to-string (out)
    (loop for c across (page-url-path page)
          when (char= c #\/)
          do (write-string "../" out))))

(defun render-nav (out site page root)
  (labels ((item (node)
             (if (nav-item-page node)
                 (let ((target (nav-item-page node)))
                   (format out
                           "<li><a href=\"~A~A\"~A>~A</a></li>"
                           root
                           (escape-html (page-url-path target))
                           (if (string= (page-url-path target)
                                        (page-url-path page))
                               " class=\"current\" aria-current=\"page\""
                               "")
                           (escape-html (nav-item-title node))))
                 (progn
                   (format out
                           "</ul><p class=\"nav-heading\">~A</p><ul>"
                           (escape-html (nav-item-title node)))
                   (mapc #'item (nav-item-children node))))))
    (write-string "<ul>" out)
    (mapc #'item (site-nav site))
    (write-string "</ul>" out)))

(defun render-toc (out page)
  (write-string "<ul>" out)
  (dolist (heading (page-headings page))
    (format out
            "<li class=\"level-~D\"><a href=\"#~A\">~A</a></li>"
            (heading-level heading)
            (escape-html (heading-id heading))
            (escape-html (heading-text heading))))
  (write-string "</ul>" out))

(defun render-page-document (site page)
  (let* ((root (site-root-prefix page))
         (title
          (if (string= (page-url-path page) "")
              (site-title site)
              (format nil "~A - ~A" (page-title page) (site-title site))))
         (description (page-description-text page))
         (url (canonical-url site page)))
    (with-output-to-string (out)
      (progn
        (format out
                "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>~A</title><meta name=\"description\" content=\"~A\"><link rel=\"canonical\" href=\"~A\"><link rel=\"alternate\" type=\"text/plain\" href=\"index.org\">"
                (escape-html title)
                (escape-html description)
                (escape-html url))
        (when (site-favicon site)
          (format out
                  "<link rel=\"icon\" href=\"~A~A\">"
                  root
                  (escape-html (site-favicon site)))))
      (loop for (key value) in `(("og:title" ,title)
                                 ("og:description" ,description)
                                 ("og:url" ,url)
                                 ("og:type" "article")
                                 ("og:site_name" ,(site-title site)))
            do (format out
                       "<meta property=\"~A\" content=\"~A\">"
                       key
                       (escape-html value)))
      (format out
              "<script type=\"application/ld+json\">{\"@context\":\"https://schema.org\",\"@graph\":[{\"@type\":\"TechArticle\",\"headline\":~A,\"description\":~A,\"url\":~A},{\"@type\":\"BreadcrumbList\",\"itemListElement\":["
              (json-string (page-title page))
              (json-string description)
              (json-string url))
      (loop for (name . path) in (append (page-breadcrumbs page)
                                         (list
                                          (cons (page-title page)
                                                (page-url-path page))))
            for i from 1
            do (when (> i 1)
                 (write-char #\, out)) (format out
                                               "{\"@type\":\"ListItem\",\"position\":~D,\"name\":~A,\"item\":~A}"
                                               i
                                               (json-string name)
                                               (json-string
                                                (concatenate 'string
                                                             (site-site-url
                                                              site)
                                                             path))))
      (format out
              "]}]}</script><script>try{var t=localStorage.getItem('orgsite-theme');if(t==='light'||t==='dark')document.documentElement.dataset.theme=t}catch(e){}</script><link rel=\"stylesheet\" href=\"~Aassets/orgsite.css\"><script defer src=\"~Aassets/orgsite.js\"></script></head><body data-root=\"~A\">"
              root
              root
              root)
      (format out
              "<a class=\"skip\" href=\"#main\">Skip to content</a><header class=\"topbar\"><div class=\"top-inner\"><details class=\"mobile-menu\"><summary aria-label=\"Open navigation\">☰</summary><nav aria-label=\"Mobile navigation\">")
      (render-nav out site page root)
      (format out
              "</nav></details><a class=\"brand\" href=\"~A\"><strong><span class=\"brand-mark\" aria-hidden=\"true\"></span>~A</strong><span>~A</span></a><div class=\"top-actions\"><div class=\"search\" hidden><label for=\"search\">Search</label><input id=\"search\" type=\"search\" placeholder=\"Search documentation\" autocomplete=\"off\"><button class=\"search-submit\" type=\"button\" aria-label=\"Search documentation\"><svg class=\"od-icon\" viewBox=\"0 0 24 24\" aria-hidden=\"true\"><circle cx=\"10.5\" cy=\"10.5\" r=\"6.5\"></circle><path d=\"m16 16 4 4\"></path></svg></button><div id=\"results\" class=\"results\" hidden></div></div><a class=\"github\" href=\"~A\" aria-label=\"GitHub repository\"><svg class=\"od-icon\" viewBox=\"0 0 24 24\" aria-hidden=\"true\"><path d=\"M8 19c-4 1-4-2-5-2m10 4v-3c0-1 .3-1.5.7-2-3.2-.4-6.5-1.6-6.5-7A5.4 5.4 0 0 1 8.6 5c-.2-.6-.5-2 0-3 0 0 1.2-.4 3.4 1.3a12 12 0 0 1 6 0C20.2 1.6 21.4 2 21.4 2c.5 1 .2 2.4 0 3a5.4 5.4 0 0 1 1.4 4c0 5.4-3.3 6.6-6.5 7 .4.5.7 1.2.7 2v3\" transform=\"translate(-3 0)\"></path></svg><span>GitHub</span></a><label class=\"theme-label\" for=\"theme\">Theme</label><select id=\"theme\"><option value=\"auto\">Auto</option><option value=\"light\">Light</option><option value=\"dark\">Dark</option></select></div></div></header>"
              root
              (escape-html (site-title site))
              (escape-html (site-description site))
              (escape-html (site-repo-url site)))
      (write-string
       "<div class=\"layout\"><nav class=\"sidebar\" aria-label=\"Documentation navigation\">"
       out)
      (render-nav out site page root)
      (write-string
       "</nav><main id=\"main\"><details class=\"mobile-toc\"><summary>On this page</summary><nav aria-label=\"On this page\">"
       out)
      (render-toc out page)
      (write-string
       "</nav></details><article><nav class=\"eyebrow\" aria-label=\"Breadcrumb\">"
       out)
      (dolist (crumb (page-breadcrumbs page))
        (format out
                "<a href=\"~A~A\">~A</a> <span>/</span> "
                root
                (escape-html (cdr crumb))
                (escape-html (car crumb))))
      (format out
              "~A</nav><h1>~A</h1>~A</article><footer class=\"page-footer\"><nav class=\"page-links\" aria-label=\"Adjacent pages\">"
              (escape-html (page-title page))
              (escape-html (page-title page))
              (or (page-body-html page) ""))
      (loop for (target label) in `((,(page-prev page) "Previous")
                                    (,(page-next page) "Next"))
            when target
            do (format out
                       "<a href=\"~A~A\"><small>~A</small>~A</a>"
                       root
                       (escape-html (page-url-path target))
                       label
                       (escape-html (page-title target))))
      (format out
              "</nav><div class=\"footer-meta\"><a href=\"~A/edit/main/docs/src/~A\">Edit this page</a><a href=\"index.org\">View Org source</a></div></footer></main><aside class=\"toc\"><p>On this page</p><nav aria-label=\"On this page\">"
              (escape-html (string-right-trim "/" (site-repo-url site)))
              (escape-html (page-source-path page)))
      (render-toc out page)
      (write-string "</nav></aside></div></body></html>" out))))

(defun render-404-document (site)
  (render-page-document site
                        (make-page :title
                                   "Page not found"
                                   :url-path
                                   ""
                                   :source-path
                                   "index.org"
                                   :body-html
                                   "<p>The requested page was not found.</p>")))

(defun theme-assets ()
  (loop for name in '("orgsite.css" "orgsite.js")
        for path = (asdf:system-relative-pathname "orgsite"
                                                  (format nil "assets/~A" name))
        collect (cons (format nil "assets/~A" name)
                      (with-open-file (in path :external-format :utf-8)
                        (let ((content (make-string (file-length in))))
                          (subseq content 0 (read-sequence content in)))))))
