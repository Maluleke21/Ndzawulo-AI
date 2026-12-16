"""Small diagnostic set, separate from the training phrases and UI examples."""

from datetime import date

from engine import analyse

cases = [
    (True, "Zinhle will organise the workshop by Tuesday."),
    (True, "Please collect the slides from Yusuf."),
    (True, "Could you reschedule the handover?"),
    (True, "Palesa needs to sign the invoice."),
    (True, "I’ll sort out the travel request."),
    (True, "Nina agreed to send a new invite."),
    (True, "The budget still needs approval from Peter."),
    (True, "Would you mind chasing accounts?"),
    (True, "Someone must check the guest list."),
    (True, "Renew the subscription by 4 April."),
    (False, "The meeting was cancelled."),
    (False, "The report is ready."),
    (False, "Please do not share the draft."),
    (False, "We sent the document last week."),
    (False, "The pilot will be ready on Thursday."),
    (False, "Review comments were positive."),
    (False, "Tomorrow is a holiday."),
    (False, "The price will increase tomorrow."),
    (False, "Our client liked the layout."),
    (False, "We already paid the invoice."),
]
if __name__ == "__main__":
    from collections import Counter

    results = Counter()
    for expected, sentence in cases:
        actual = bool(analyse(sentence, date(2026, 12, 16))["tasks"])
        results[expected, actual] += 1
        if actual != expected:
            print("Missed" if expected else "False alarm", sentence)
    print(results)
