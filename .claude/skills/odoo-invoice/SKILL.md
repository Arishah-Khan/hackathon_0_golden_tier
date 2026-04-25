# Skill: /odoo-invoice

Create and manage invoices in Odoo accounting system.

## When to use
- User types `/odoo-invoice`
- User asks to create an invoice, bill a client, or send invoice
- WhatsApp/email request detected for invoice generation

## Steps

1. **Gather invoice details** - ask user if not provided:
   - Customer name
   - Amount
   - Description of service/product
   - Due date (default: 30 days)

2. **Create invoice in Odoo** using MCP:
   - Call `odoo_create_invoice` with the details
   - This creates a DRAFT invoice (not yet sent)

3. **Create approval request** at `/Approvals/Pending/INVOICE_[customer]_[date].md`:

```markdown
---
type: approval_request
action: confirm_invoice
invoice_id: [id]
customer: [name]
amount: $[amount]
description: [description]
due_date: [date]
created: [timestamp]
status: pending
---

## Invoice Ready for Confirmation

**Customer:** [name]
**Amount:** $[amount]
**Description:** [description]
**Due Date:** [date]
**Invoice ID:** [id]

## To Confirm & Post Invoice
Move this file to /Approvals/Approved/

## To Cancel
Move this file to /Approvals/Rejected/
```

4. **Log the action** in `/Logs/YYYY-MM-DD.md`

5. **Notify user** that invoice is created as draft and awaiting approval

## Notes
- NEVER auto-confirm invoices - always require human approval
- Invoice ID is needed to confirm later
- Customer will be created in Odoo if not found
- All amounts in USD by default
