# Publish the AGI-XAT Research Observatory

This static publication site is isolated on the `website/agixat-research-observatory` branch under `docs/`. It does not modify the default branch or include experiment archives, datasets, source bundles, attempt logs, checksums, or internal artifacts.

## Enable GitHub Pages

1. Open https://github.com/m92523253-svg/AGI-x/settings/pages
2. Under **Build and deployment**, choose **Deploy from a branch**.
3. Select branch `website/agixat-research-observatory`.
4. Select folder `/docs`, then save.
5. Wait for the Pages deployment workflow to finish. The expected initial address is `https://m92523253-svg.github.io/AGI-x/`.

GitHub Pages supports public repositories on GitHub Free. The site files are plain HTML and CSS; no Lovable credits, build service, Render backend or paid hosting plan is needed for this static publication.

## Connect agixat.org later

Do not add a `CNAME` file or change DNS until the domain is actually registered and under the project owner's control.

After registration:
1. Verify domain ownership in GitHub Pages settings before configuring DNS.
2. In repository Settings → Pages → Custom domain, enter `agixat.org` and save.
3. At the registrar, configure the apex A records to GitHub Pages:
   - `185.199.108.153`
   - `185.199.109.153`
   - `185.199.110.153`
   - `185.199.111.153`
4. Configure `www` as a CNAME to `m92523253-svg.github.io`.
5. Once DNS has propagated and GitHub has issued the certificate, enable **Enforce HTTPS**.
6. Keep `agixat.org` as the primary custom domain; with both apex and www correctly configured, GitHub Pages handles the www/apex redirect.

DNS propagation and certificate issuance can take time. Confirm both hostnames and HTTPS before announcing the domain.

## Search indexing

The site includes `robots.txt` and `sitemap.xml` for the initial GitHub Pages URL. Once the custom domain is active:
1. Update all sitemap URLs to `https://agixat.org/`.
2. Update the sitemap directive in `robots.txt`.
3. Add `agixat.org` as a Domain property in Google Search Console and complete DNS TXT verification.
4. Submit `https://agixat.org/sitemap.xml`.

Google indexing is not guaranteed and can take days or longer. Search Console submission is a discovery request, not a ranking guarantee.

## Content policy

Publish written explanations, research notes, methodology and qualified progress summaries only. Do not add private experiment files, raw datasets, attempt logs, source archives, checksums, secrets or internal artifacts.
