# Acme Corp IT Onboarding Policy

**Document Version:** 3.2  
**Effective Date:** January 1, 2025  
**Owner:** IT Security & Operations Team

---

## 1. Password Policy

All employees must adhere to the following password requirements for all Acme Corp systems:

- **Minimum Length:** Passwords must be at least **14 characters** long.
- **Complexity:** Passwords must contain at least one uppercase letter, one lowercase letter, one number, and one special character (e.g., `!`, `@`, `#`, `$`).
- **Expiration:** Passwords expire every **90 days**. You will receive a reminder 14 days before expiration.
- **Reuse:** You cannot reuse any of your last **12 passwords**.
- **MFA Required:** Multi-Factor Authentication (MFA) via Okta Verify is **mandatory** for all corporate accounts. See the FAQ for setup instructions.
- **Sharing Prohibited:** Sharing your password with any person, including IT staff, is a violation of company policy and may result in disciplinary action. Acme IT will **never** ask for your password.
- **Breach Response:** If you suspect your password has been compromised, reset it immediately via the Okta portal and report the incident to `security@acmecorp.com`.

---

## 2. Acceptable Use Policy (AUP)

### 2.1 Permitted Uses
Corporate IT resources (laptops, network, software licenses, cloud services) are provided for **business purposes**. Limited personal use that does not interfere with work duties is permitted.

### 2.2 Prohibited Activities
The following activities are strictly prohibited on Acme Corp systems and networks:

- Installing unlicensed or pirated software.
- Accessing, downloading, or distributing illegal content.
- Circumventing security controls (e.g., disabling antivirus, using personal VPNs to bypass the corporate VPN).
- Using company resources for personal commercial activities or a secondary business.
- Mining cryptocurrency or using excessive computational resources for non-business tasks.
- Sharing confidential company data (source code, customer data, financial data) via personal email or unapproved cloud storage (e.g., personal Google Drive, Dropbox).

### 2.3 Monitoring
Acme Corp reserves the right to monitor all activity on its networks and devices to ensure compliance with this policy. Employees have no expectation of privacy on company-owned equipment.

---

## 3. Software Installation Policy

### 3.1 Approved Software
A catalog of pre-approved software is available in the **Acme Software Center** (accessible via the Start menu on Windows or the Applications folder on macOS). Employees can self-install any software from this catalog.

### 3.2 Requesting New Software
If you need software not in the catalog:
1. Submit a **Software Request Ticket** via the IT portal at `helpdesk.acmecorp.com`.
2. The IT Security team will review the request within **5 business days**.
3. If approved, IT will push the installation to your device remotely.

### 3.3 Prohibited Software
- Peer-to-peer (P2P) file-sharing clients (e.g., BitTorrent).
- Unapproved remote access tools (use the company-approved solution, Zoom or Teams).
- Any software flagged as malware or adware.

---

## 4. Data Handling & Classification

| Classification | Examples | Handling Rules |
|---|---|---|
| **Public** | Marketing materials, public website | No restrictions |
| **Internal** | Company announcements, org charts | Do not share externally |
| **Confidential** | Customer data, financial reports | Encrypt in transit; restricted access |
| **Restricted** | Source code, trade secrets, PII | Requires approval; audit log maintained |

All employees must complete the annual **Data Privacy & Security Training** within their first 30 days and every year thereafter.

---

## 5. Device & Endpoint Policy

- **Company Devices:** All company-issued laptops have **CrowdStrike Falcon** (EDR/antivirus) and **Jamf Pro** (MDM for Macs) or **Intune** (MDM for Windows) pre-installed. Do not uninstall or disable these agents.
- **BYOD (Bring Your Own Device):** Personal devices can be used for email and calendar via the **Outlook mobile app** only. They cannot be used to access the corporate network or code repositories.
- **Lost/Stolen Devices:** Report immediately to `security@acmecorp.com` and call the IT Help Desk at `1-800-ACME-ITS`. Remote wipe will be initiated.

---

## 6. Incident Reporting

All security incidents must be reported within **4 hours** of discovery. This includes:
- Phishing emails (forward to `phishing@acmecorp.com`).
- Suspected malware infections.
- Unauthorized access to your accounts.
- Any violation of this policy you witness.

Contact the IT Security team at `security@acmecorp.com` or via the `#it-security` Slack channel for urgent matters.
