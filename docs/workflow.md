# ERP Workflow

```mermaid
flowchart TD
  A[Client profile input] --> B[Strategy generator]
  B --> C[SEO / AEO / GEO plan]
  B --> D[Social calendar]
  B --> E[Paid campaign plan]
  B --> F[Events and offline marketing]
  C --> G[Daily tasks]
  D --> H[Approval queue]
  E --> H
  F --> G
  H -->|Approved| I[UI.Vision export / local Selenium task]
  H -->|Needs edit| D
  I --> J[Draft or schedule post]
  J --> K[Screenshot proof]
  K --> L[Automation logs]
  M[Comments/messages] --> N[Reply suggestion]
  N --> H
  O[Leads] --> P[Pipeline scoring]
  P --> Q[Follow-up reminders]
  G --> R[Daily report]
  L --> R
  Q --> R
  R --> S[Review and next-day plan]
```

## Daily workflow

1. Check dashboard.
2. Review today's posts.
3. Approve or edit content.
4. Follow up hot leads.
5. Run UI.Vision/local automation only for approved items.
6. Check logs and screenshots.
7. Generate daily report.

## Weekly workflow

1. Review keyword and content progress.
2. Review pipeline value and proposal status.
3. Review campaign performance.
4. Generate next week's content.
5. Update event research and offline marketing tasks.

## Monthly workflow

1. Generate monthly client report.
2. Refresh strategy and SEO plan.
3. Update seasonal campaigns.
4. Archive old data backup.
5. Review risks and account safety.
