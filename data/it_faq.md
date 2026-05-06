# Acme Corp IT FAQ — New Employee Guide

**Document Version:** 2.1  
**Last Updated:** January 2025  
**Contact:** IT Help Desk — `helpdesk@acmecorp.com` | Slack: `#it-help`

---

## Section 1: Corporate VPN (Cisco AnyConnect)

### Q: How do I connect to the corporate VPN?

The corporate VPN is required to access internal tools like Jira, Confluence, the intranet, and code repositories from outside the office.

**Step-by-Step Instructions:**

1. **Install the VPN Client:**
   - macOS: Open `Self Service` and install **Cisco AnyConnect Secure Mobility Client**.
   - Windows: Open **Acme Software Center** from the Start menu and install **Cisco AnyConnect**.
   - If you're setting up for the first time and don't have Software Center yet, download from `vpn.acmecorp.com/download`.

2. **Launch AnyConnect:**
   - Open Cisco AnyConnect from your Applications (Mac) or Start menu (Windows).

3. **Enter the VPN Server Address:**
   - Type `vpn.acmecorp.com` in the server field and click **Connect**.

4. **Authenticate:**
   - Enter your **Acme username** (your work email without `@acmecorp.com`).
   - Enter your **Acme password**.
   - When prompted for **MFA**, open the **Okta Verify** app on your phone and enter the 6-digit code, or tap **Push Notification** to approve.

5. **Confirm Connection:**
   - The AnyConnect icon in your taskbar/menu bar will show a green lock when connected.
   - You can verify by visiting `intranet.acmecorp.com` — it should load without error.

**Common VPN Issues:**
- **"Authentication Failed":** Double-check your username (no `@acmecorp.com` suffix) and ensure your Okta MFA is configured.
- **"Unable to Connect":** Try a different network. Some hotel/public Wi-Fi networks block VPN ports. Contact IT if the issue persists.
- **Slow VPN speeds:** Enable **Split Tunneling** mode by contacting IT Support — this routes only corporate traffic through the VPN.

---

## Section 2: Okta MFA Setup

### Q: How do I set up Okta Multi-Factor Authentication (MFA)?

Okta is Acme Corp's Single Sign-On (SSO) and MFA platform. It secures access to all cloud applications (Google Workspace, GitHub, Jira, Slack, AWS Console, etc.).

**Step-by-Step MFA Setup:**

1. **Receive Your Okta Activation Email:**
   - Check your **personal email** (the one you gave HR) for an email from `noreply@acmecorp.okta.com` with the subject "Activate your Acme Corp Okta account."
   - The link is valid for **7 days**.

2. **Set Your Okta Password:**
   - Click the activation link and create a strong password following the Acme Password Policy (min 14 chars, complexity required).

3. **Enroll MFA — Okta Verify App (Recommended):**
   - Download **Okta Verify** from the App Store (iOS) or Google Play Store (Android).
   - In the Okta enrollment screen, choose **Set up** next to "Okta Verify."
   - Open Okta Verify on your phone, tap `+` to add an account, and scan the QR code shown on your screen.
   - Okta will display a test code — enter it to confirm enrollment.

4. **Enroll MFA — Google Authenticator (Alternative):**
   - Choose **Google Authenticator** as your MFA method.
   - Open Google Authenticator, tap `+`, scan the QR code.
   - Enter the 6-digit code to confirm.

5. **Save Backup Codes:**
   - After MFA enrollment, download and securely store your **10 backup codes**. These are one-time-use codes for when you can't access your phone.
   - Store them in a password manager like **1Password** (Acme provides a license — request access via IT).

6. **Test Your Login:**
   - Go to `acmecorp.okta.com` and log in with your new credentials.
   - Complete the MFA challenge to confirm everything works.

**MFA Troubleshooting:**
- **Lost your phone / new phone:** Contact IT at `helpdesk@acmecorp.com` to reset your MFA enrollment. They will verify your identity before resetting.
- **Backup codes not working:** If all backup codes are used, contact IT immediately.
- **Push notification not arriving:** Check your phone's notification settings for Okta Verify. Alternatively, use the 6-digit TOTP code instead of push.

---

## Section 3: Accessing the Intranet & Key Internal Tools

### Q: How do I access the company intranet?

The **Acme Intranet** (`intranet.acmecorp.com`) is the central hub for company news, HR documents, IT policies, team directories, and internal wikis.

**Access Requirements:**
- You must be connected to the **corporate VPN** or be on the office Wi-Fi (`AcmeCorp-Secure`).
- Log in with your **Okta SSO credentials** — click "Sign In with Okta" on the intranet homepage.

**Key Links on the Intranet:**
- **HR Portal:** `intranet.acmecorp.com/hr` — Benefits enrollment, PTO requests, payroll.
- **IT Help Desk:** `intranet.acmecorp.com/it` or `helpdesk.acmecorp.com` — Submit support tickets.
- **Software Catalog:** `intranet.acmecorp.com/software` — Request and download approved software.
- **Org Chart:** `intranet.acmecorp.com/orgchart` — Find teams and managers.

### Q: How do I set up my Acme email (Google Workspace / Gmail)?

1. Go to `mail.acmecorp.com` or open Gmail and add your Acme account.
2. Sign in with `yourname@acmecorp.com`.
3. You will be redirected to the Okta SSO login — use your Okta credentials.
4. Complete MFA when prompted.
5. For mobile: In Gmail app, add a new Google account using `yourname@acmecorp.com` — Okta SSO will handle authentication.

### Q: How do I request access to GitHub?

Acme uses a private GitHub organization (`github.com/AcmeCorp`) for all code repositories.

1. Ensure you have a personal GitHub account (or create one at `github.com`).
2. Go to the IT portal (`helpdesk.acmecorp.com`) and submit a **"GitHub Access Request"** ticket.
3. Provide your **GitHub username** in the ticket.
4. IT will add you to the Acme GitHub Organization and the appropriate teams within **1 business day**.
5. You will receive an email invitation to `github.com/AcmeCorp` — **accept it within 7 days**.
6. Set up **SSO for GitHub:** Go to `github.com/orgs/AcmeCorp/sso` and authenticate with your Okta credentials to link accounts.

---

## Section 4: Hardware & Peripherals

### Q: My laptop won't turn on / is having hardware issues. What do I do?

- **First:** Try a hard reset by holding the power button for 10 seconds.
- **If that fails:** Contact IT at `helpdesk@acmecorp.com` or call `1-800-ACME-ITS`.
- Remote employees will receive a prepaid shipping label to send the device to the IT depot for repair/replacement.
- In-office employees should visit the IT Help Desk on Floor 2 of the main building.

### Q: Can I use multiple monitors?

Yes! Check the **Acme Software Center** for the correct dock/monitor driver for your laptop model. The IT team can assist with the initial monitor setup during your first week — submit a ticket to schedule a setup session.

---

## Section 5: Getting Additional Help

- **Slack Channel:** `#it-help` — fastest response during business hours (9am-6pm PT).
- **Email:** `helpdesk@acmecorp.com` — for non-urgent requests, response within 4 hours.
- **Phone:** `1-800-ACME-ITS` — for urgent issues or if you cannot access Slack/email.
- **Self-Service Portal:** `helpdesk.acmecorp.com` — submit and track tickets, browse the knowledge base.
- **After-Hours Emergencies:** Call the on-call IT line at `1-800-ACME-911` for security incidents or total system outages.
