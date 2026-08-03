# Quick Start: Document Upload Feature

## 60-Second Quick Start

### I want to create a compliance spec from my SSDC policy

1. Click **"📤 Upload Document"** → select your SSDC policy PDF
2. Click **"📋 Policy"** template button  
3. Click **"💬 Assist"**  
4. Tell the assistant: "We need to implement this for our backend services by Q4"
5. Have 4–7 quick back-and-forths
6. Click **"Load into Editor"** when the spec is ready
7. Click **"💾 Save"** and pick a filename

**Result:** A fully structured compliance implementation spec with phases, risks, and test criteria.

---

### I want to create an app spec informed by my architecture guide

1. Click **"📤 Upload Document"** → select your architecture guide  
2. Click **"📄 Application"** template (default)
3. Click **"💬 Assist"**
4. Describe your app and how it should follow the guide
5. Get a spec that incorporates best practices from your guide
6. Save when done

---

## What Each Button Does

| Button | Purpose |
|--------|---------|
| **📤 Upload Document** | Load a PDF, Markdown, or text file into memory for use as context |
| **📄 Application** | Use the standard project spec template (no document context) |
| **🔧 Skill** | Use the skill spec template (no document context) |
| **📋 Policy** | Use the policy compliance spec template (designed for policy documents) |
| **💬 Assist** | Open the AI assistant conversation (uses uploaded document if available) |
| **✨ Improve** | Send the current spec to AI for automatic improvement |
| **💾 Save** | Save the spec to a .md file |

---

## Step-by-Step: Policy Compliance Workflow

### Step 1: Upload Your Policy Document

```
Click: 📤 Upload Document
  ↓
Choose file dialog opens
  ↓
Select: SSDC-Policy-2024.pdf (or .md or .txt)
  ↓
✅ Confirmation: "Document loaded: SSDC-Policy-2024 (2.3 MB)"
```

**Note:** Your document is loaded into memory. It will be used when you open the assistant.

### Step 2: Select the Policy Template

```
Click: 📋 Policy
  ↓
Editor resets to the policy compliance template
  ↓
Template includes sections for:
  - Policy summary
  - Functional compliance requirements
  - Implementation phases
  - Risk analysis
  - Compliance testing
  - Audit strategy
```

### Step 3: Open the Assistant with Your Policy

```
Click: 💬 Assist
  ↓
Dialog opens with your policy document loaded
  ↓
Assistant greets you and summarizes your policy
  ↓
Type your first message, e.g.:
"We need compliance for our payment processing system by end of Q3"
```

### Step 4: Have a Focused Conversation

The assistant will ask about:
- **Which systems** need to be compliant
- **Current state** — already compliant or starting from zero?
- **Timeline** — realistic implementation phases
- **Resources** — who's available for implementation?
- **Monitoring** — how will you verify ongoing compliance?

**Typical conversation takes 4–7 exchanges** (shorter than without a document because the policy is pre-loaded).

### Step 5: Review the Generated Spec

After gathering enough info, the assistant will output:

```
<SPEC>
# [Policy Name] Compliance Implementation Specification

## 1. Overview
[Filled in with your policy, timeline, team]

## 2. Policy Summary
[Extracted from your uploaded document]

## 3. Functional Compliance Requirements
[Each mapped to the policy with test criteria]

## 4. Implementation Plan
[Realistic phases with dependencies]

## 5. Testing & Validation
[Compliance testing strategy]

...
</SPEC>
```

Click **"Load into Editor"** banner to transfer to the editor.

### Step 6: Refine and Save

- **Edit** the spec in the editor (formatting toolbar available)
- **Fix** any placeholder fields
- **Add** your own notes or details
- Click **"💾 Save"** to save as `.spec.md`

---

## Common Use Cases

### Use Case 1: Security Policy Compliance

**Scenario:**
- You have a 200-page Secure Software Development Lifecycle (SSDC) policy
- You need to create an implementation plan for your engineering team

**Steps:**
1. PDF export the SSDC policy
2. Upload the PDF (extraction is automatic)
3. Select Policy template
4. Assist: "Our backend team needs full compliance by December. We have 3 engineers."
5. Get back a spec with compliance requirements, phases, and a monitoring plan
6. Save and share with your security team

**Output:** A detailed, dated implementation plan with risk analysis.

---

### Use Case 2: Standardized Application Architecture

**Scenario:**
- Your team has a best-practices architecture guide
- You want new projects to follow it automatically

**Steps:**
1. Upload your architecture guide (Markdown)
2. Select Application template
3. Assist: "Building a real-time order processing system"
4. Assistant uses the guide to inform questions
5. Spec is automatically aligned with your standards
6. New team members now have a reference spec

---

### Use Case 3: Regulatory Compliance (e.g., PCI-DSS)

**Scenario:**
- Your company handles payment cards
- You need a PCI-DSS compliance implementation spec

**Steps:**
1. Upload PCI-DSS requirements document
2. Select Policy template
3. Assist: "Payment processing API, AWS infrastructure, 6-month timeline"
4. Get a spec with:
   - Each PCI requirement mapped to system features
   - Data flow diagrams (describe in the spec)
   - Audit checklist
   - Monitoring and alerting strategy
5. Use as the basis for your implementation backlog

---

## Troubleshooting

### "I uploaded a PDF but the assistant doesn't mention it"

**Solution:**
- Make sure you see the confirmation message in the status bar
- Make sure you clicked **"💬 Assist"** (not "✨ Improve")
- Improve doesn't use document context; only Assist does

### "The extracted PDF text looks garbled"

**Solution:**
- Some PDFs (especially scanned or with complex layouts) extract poorly
- Try uploading as plain text instead
- Or copy-paste the relevant sections into a .txt file

### "I uploaded the document but want to switch to a different one"

**Note:** Currently, documents are stored in memory for the session.
- Close and reopen SpecBuilder to clear documents
- Upload the new document
- (Future: document manager UI to switch between multiple docs)

### "The assistant isn't finishing the spec (no <SPEC> tags)"

**Solution:**
- The assistant may need more back-and-forth to gather enough info
- Keep answering questions and provide more detail
- If after 10+ exchanges there's still no spec, ask: "Please generate the completed spec now"

---

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| **Ctrl+S** | Save the current spec |
| **Ctrl+B** | Bold text |
| **Ctrl+I** | Italic text |
| **Ctrl+`** | Inline code |
| **Ctrl+1** | Heading 1 |
| **Ctrl+2** | Heading 2 |
| **Ctrl+3** | Heading 3 |

---

## Tips

✅ **Do:**
- Use clear, specific names for your documents (e.g., `SSDC-Policy-2024.pdf` not `doc.pdf`)
- Ask the assistant to reference specific policy sections if needed
- Review the generated spec carefully before sharing
- Save specs with meaningful names (e.g., `SSDC-Implementation-Q3-2024.spec.md`)

❌ **Don't:**
- Rely on the spec being 100% complete — you will need to review and refine
- Upload massive documents (>10 MB) — limit key sections to <5 MB
- Close the dialog and lose a spec — always click "Load into Editor" and "Save" first
- Forget to click "Assist" — the "Improve" button doesn't use document context

---

## Next Steps

1. **Try it now** — upload a real document from your organization
2. **Refine your first spec** — you'll learn what the assistant does best
3. **Share feedback** — what worked? What didn't?
4. **Integrate with your workflow** — use spec files as living documentation

---

Need help? Check the full feature documentation: `DOCUMENT_UPLOAD_FEATURE.md`
