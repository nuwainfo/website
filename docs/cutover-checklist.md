# Before changing the production domain

- [ ] Compare the main HTML and CSS to the live Django website on desktop and mobile.
- [ ] Confirm all primary navigation, logo, original SEO copy, hero images and slider work.
- [ ] Verify all blog detail URLs, images, categories, pagination, author and tag links.
- [ ] Confirm which old URLs should redirect, and ensure no important links return 404.
- [ ] Map /shop, /accounts, basket, checkout and order services to their real independent backend or reverse proxy. **Remove the preview-only `/shop/*` redirect to `www.nuwainfo.com` before cutover, or it will loop.**
- [ ] Replace forms with validated serverless handlers and test spam protection if necessary.
- [ ] Review copyright and licensed fonts/images before public deployment.
- [ ] Back up Django database, CMS assets and URLs; document rollback procedure.
- [ ] Remove preview noindex protection **only on approved launch**.
- [ ] Test HTTP/HTTPS, canonical, robots, sitemap, analytics and page translations.
- [ ] Update DNS last, with rollback and old application available for an overlap period.
