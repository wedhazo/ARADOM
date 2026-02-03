# Aradom Bot Test Plan

## Environment
- Run mode: local / docker
- DB: sqlite / postgres
- Bot username:
- Test admin Telegram ID:

## Test Cases

### TC-01 Start
Steps:
1. Send /start
Expected:
- Welcome message
- Menu shown
Pass/Fail:

### TC-02 Catalog pagination
Steps:
1. Open Catalog
2. Click Next
Expected:
- Page changes
- Items differ
Pass/Fail:

### TC-03 Place order
Steps:
1. Select product
2. Enter quantity
3. Choose delivery/pickup
4. Confirm
Expected:
- Summary shown
- Order created
Pass/Fail:

### TC-04 Refill request
Steps:
1. Open Refill
2. Enter medication
3. Upload photo
Expected:
- Request received
Pass/Fail:

### TC-05 Support ticket
Steps:
1. Open Support
2. Submit issue
Expected:
- Ticket received
- Admin notified
Pass/Fail:

### TC-06 Ask Pharmacist
Steps:
1. Open Ask Pharmacist
2. Ask a question
Expected:
- Safe response
- Disclaimer included
Pass/Fail:
