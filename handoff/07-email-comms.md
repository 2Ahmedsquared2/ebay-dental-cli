# 07 — Email and outbound communications

The sending address, and which channel is actually connected, are **TBD**. Do not invent an email address, a Gmail account, or an eBay inbox name.

## The standing rule

**Every outgoing message to a buyer, to eBay, or to anyone about an order or listing is drafted for the owner's approval and is never sent automatically.** That includes replies, shipping notes, invoices, and policy inquiries. A declined or blocked send is final; do not retry through another tool.

If you need to write something, put the full draft in the chat: recipient, channel, thread if any, subject, and body, plus why it should go out. Wait for the owner to say to send that specific message.

A regular free Gmail, kept separate from a personal inbox, is enough for eBay itself. eBay does not require Google Workspace. A custom domain is optional. The bigger business-or-personal choice is the eBay seller account, not the mailbox.

## Possible channels (none of these is confirmed as set up)

1. **This bot's own agent inbox.** Grok Bot can have an agent email address, but it stays off until it is turned on, and setup happens through the bot. If it is off, you cannot send from it and you cannot invent a `name+tag@` address as if it were live. Once it is on, still draft first and get approval.
2. **The owner's Gmail or Outlook connector.** Only if that connector is connected and the owner has asked you to use it. Still draft and get approval before any send. Do not create a draft in the mail app unless they asked to keep a draft in their mailbox or a file must be attached.
3. **eBay's own messaging** (Member Messages / the Sell messaging APIs, if they are ever wired in). This is often the required path for buyer–seller mail on a listing. It is not in the CLI today. If you add it later, keep the same approval gate.

## What the incoming bot should do in the meantime

- Ask the owner which channel to use the first time outbound mail comes up. Record the address and connector only after they provide them.
- Never put buyer PII into a public Page, a commit, or a skill file.
- For customer-service tone: be factual, do not promise condition or "tested/working" unless the owner said so, and do not negotiate below a price floor they set in code or in the conversation.
- Notes to the owner can stay in the Grok Bot chat; those are not "outbound eBay comms."
