# IF LAB

Public brand website: https://iflabnext.com/

IF LAB connects AI, data, education and practical technology. See the official website for services, NOLCO activities and the ASNM prototype.

Public enquiries: contact@iflabnext.com

This repository contains public website source. Internal operating documents, private educational materials and credentials must not be committed here. Changes are checked before deployment. Public website content and downloadable materials remain subject to their stated usage terms.


## Project inquiries
The public form submits JSON over HTTPS to the dedicated inquiry Worker at `https://inquiry.iflabnext.com/api/inquiry`. The Worker source is `worker/inquiry.mjs`; deploy it to the separate Cloudflare Worker `iflab-inquiry`, not ASNM. It accepts only the IF LAB origin, verifies Turnstile, enforces request limits, and sends plain-text mail to fixed verified destinations. Runtime bindings: `SEND_EMAIL`, `INQUIRY_LIMIT`; encrypted production secrets: `TURNSTILE_SECRET`, `IFLAB_DESTINATION`, `ASNM_DESTINATION`. Never place their values in this public repository. No inquiry database or message-body logging is used. Test with `node scripts/test_inquiry_worker.mjs`.
