# WaitLess — Post-Deploy Live Checklist

Run these checks after every AWS deployment:

1. **API Smoke Test:**
   ```powershell
   python scripts/smoke_test.py --api-url <ApiUrl> --queue-id <SeededQueueId>
   ```
   Confirm all 5 checks print `PASS`.
2. **Auth Guard Check:** Confirm `GET <ApiUrl>/my/queues` without an `Authorization` header returns `401`.
3. **Frontend Deep Links:** Open `<CloudFrontUrl>/q/<queueId>`, `<CloudFrontUrl>/staff`, and `<CloudFrontUrl>/board/<queueId>` and refresh the browser (verifies CloudFront `403`/`404` → `/index.html` SPA routing).
4. **HTTPS & CORS:** Confirm the frontend loads over `https://` and browser DevTools Network tab shows zero CORS errors.
5. **CloudWatch Logs & Billing:** Check `/aws/lambda/...` log groups for clean JSON log lines (no names/emails) and verify Billing/Cost Explorer stays within Free Tier / budget.
