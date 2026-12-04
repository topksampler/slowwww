# slowwww user journey: me, then family, then friends

Draft, 2026-10-16. The rule behind every step: the reader never learns a new behavior. Each touchpoint is something they already do every day. slowwww only shows up where they already are.

## Where people already are

```
  WHAT THEY ALREADY DO                   WHAT IT BECOMES IN SLOWWWW
  -------------------------------------  ------------------------------------------
  forward things on WhatsApp         ->  forward a link to slowwww = add to wishlist
  send voice notes                   ->  "I want to understand X" = a wish, no link needed
  save to YouTube Watch Later        ->  a playlist called "slow" = wishlist, synced
  subscribe to newsletters, never    ->  forward-to address; the unread pile becomes
    read them                              the magazine section
  get the newspaper at 6:30 am       ->  the issue comes with it, same hawker, same time
  pay by UPI                         ->  UPI autopay mandate, no card, no app
  scribble on paper                  ->  pen marks are the feedback
  click a photo of a page            ->  photo on WhatsApp = feedback, read by Claude
  pass the paper to someone at home  ->  the copy itself is the invite
```

No app, no login, no form. The WhatsApp number is the account.

## Stage 1: just me

```
  DAY                                                       NIGHT
  saw a video  --forward-->  slowwww: "Got it. 3 mornings,   9 pm: "Tomorrow: BPE part 2,
  saw a tweet                 starts Thu."                    28 min. Reply 'swap' to change."
  voice note: "I want to                                        |
  get Carnatic ragas"                                           v
                                                           pipeline builds the issue,
                                                           PDF goes to the print shop
  MORNING                                                       |
  6:30 am issue at the door  <----------------------------------+
  read with chai, pen in hand
  photo of the marked page --> curator and scheduler learn --> tomorrow is a bit better

  SUNDAY
  "Your week: 5 issues, 2h 40m. Next up? 1) Ragas  2) Finish tokenizers  3) Surprise me"
  reply with a number
```

What has to exist for this: a WhatsApp number (WhatsApp Business app is enough at first, Claude reads and replies through it later), the current pipeline, one print shop, and Lalith as the delivery person.

## Stage 2: family

Onboarding is a gift, done by the giver, not the reader.

1. Lalith sends slowwww: "Add Amma. Likes gardening, temple history, reads Kannada and English. Mornings." That is the whole signup.
2. The curator finds one thing she already wanted (Lalith can forward it) and builds issue 1. Her name is on the masthead, with a one-line note from Lalith.
3. It prints with Lalith's copy. Same shop, same run, same hand delivery.
4. She never has to message anyone. If she does (a photo, a voice note, a forwarded link), it all works. If she does not, the scheduler reads silence as "fine, keep going" and Lalith can relay what she says at dinner.

New overhead per family member: one extra copy in the print run.

## Stage 3: friends

The printed copy is the distribution.

- Back page of every issue: "Want mornings like this? WhatsApp 'slow' to +91 ... and tell us one thing you have been meaning to read." A QR code opens that chat.
- A friend who sees the issue on a desk or coffee table, or gets handed a copy, starts in one message. Their first reply from slowwww asks one question: "What have you saved and never got to?"
- "Pass this on" is built in. An issue made for one reader can be printed a second time, with the friend's name on it, by replying 'gift' to the evening message.
- Delivery scales by riding the newspaper hawker network that already reaches every Bangalore doorstep by 7 am. The print shop hands the hawker a bundle sorted by route. Each new reader is one more sheet in a route the hawker already walks.

## What stays manual at first, on purpose

| Step | Stage 1 | Stage 2 | Stage 3 |
|---|---|---|---|
| Reading WhatsApp, updating wishlists | Claude in this project | same | Claude through the WhatsApp Business API |
| Printing | one shop | same run | same shop, sorted by route |
| Delivery | Lalith | Lalith | hawker, paid per copy |
| Payment | none | none | UPI autopay |

Nothing in the list needs to be built before Stage 2. Stage 3 needs the WhatsApp API hookup, the back-page QR, and one hawker agreement.

## Open questions

- Morning slot: with the newspaper at 6:30, or evening for next-day reading?
- Languages: Kannada or Hindi editions for family members, written in their language from English sources?
- Silence: how many unread days before the scheduler slows down or asks?
