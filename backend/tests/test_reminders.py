from datetime import date

from app.models import ReminderLog
from app.services.reminders import send_rehearsal_reminders
from tests.helpers import FakeMailbox, add_profile, add_rehearsal, sign

TODAY = date(2026, 12, 14)
TOMORROW = date(2026, 12, 15)


def run(db, mailbox):
    return send_rehearsal_reminders(db, mailbox, TODAY)


def test_everybody_signed_up_for_tomorrow_gets_a_reminder(db):
    mailbox = FakeMailbox()
    day = add_rehearsal(db, TOMORROW, location="Local d'assaig")
    for name in ("Anna", "Pere"):
        sign(db, day, add_profile(db, name))
    assert run(db, mailbox) == 2
    assert mailbox.to() == ["anna@example.org", "pere@example.org"]
    message = mailbox.sent[0]
    assert message.subject == "Demà tens assaig · Dimarts, 15 de desembre de 2026"
    assert "20:30" in message.html and "Local d&#39;assaig" in message.html
    assert "/assajos" in message.html and "/perfil" in message.html


def test_it_never_emails_the_same_person_twice(db):
    mailbox = FakeMailbox()
    day = add_rehearsal(db, TOMORROW)
    sign(db, day, add_profile(db, "Anna"))
    assert run(db, mailbox) == 1
    assert run(db, mailbox) == 0  # a second run (or a second server) sends nothing
    assert len(mailbox.sent) == 1 and db.query(ReminderLog).count() == 1


def test_someone_who_signs_up_after_the_first_run_still_gets_theirs(db):
    mailbox = FakeMailbox()
    day = add_rehearsal(db, TOMORROW)
    sign(db, day, add_profile(db, "Anna"))
    run(db, mailbox)
    sign(db, day, add_profile(db, "Tard"))
    assert run(db, mailbox) == 1 and mailbox.to() == ["anna@example.org", "tard@example.org"]


def test_only_tomorrows_rehearsals_and_only_people_who_want_it(db):
    mailbox = FakeMailbox()
    tomorrow = add_rehearsal(db, TOMORROW)
    later = add_rehearsal(db, date(2026, 12, 22))
    today = add_rehearsal(db, TODAY)
    yes = add_profile(db, "Si")
    opted_out = add_profile(db, "No", notify_rehearsals=False)
    gone = add_profile(db, "Baixa", is_active=False)
    for person in (yes, opted_out, gone):
        sign(db, tomorrow, person)
    for other in (later, today):
        sign(db, other, yes)
    assert run(db, mailbox) == 1 and mailbox.to() == ["si@example.org"]


def test_each_person_gets_their_own_email(db):
    mailbox = FakeMailbox()
    day = add_rehearsal(db, TOMORROW)
    for name in ("Anna", "Pere"):
        sign(db, day, add_profile(db, name))
    run(db, mailbox)
    for message in mailbox.sent:
        other = "pere@example.org" if message.to.startswith("anna") else "anna@example.org"
        assert other not in message.html


def test_the_scheduler_is_wired_to_the_daily_job():
    from app.jobs import REMINDER_HOUR, run_reminders

    assert REMINDER_HOUR == 18 and callable(run_reminders)


def test_a_cancelled_rehearsal_sends_no_reminder(db):
    from datetime import UTC, datetime

    mailbox = FakeMailbox()
    day = add_rehearsal(db, TOMORROW)
    sign(db, day, add_profile(db, "Anna"))
    day.cancelled_at = datetime.now(UTC)
    db.commit()
    assert run(db, mailbox) == 0 and mailbox.sent == []


def test_reminders_also_go_out_as_push_to_the_same_people(db):
    from tests.helpers import FakePush

    mailbox, pushbox = FakeMailbox(), FakePush()
    day = add_rehearsal(db, TOMORROW)
    anna = add_profile(db, "Anna")
    quiet = add_profile(db, "Quiet", push_rehearsals=False)
    sign(db, day, anna)
    sign(db, day, quiet)
    assert send_rehearsal_reminders(db, mailbox, TODAY, pushbox) == 2  # both are emailed
    assert pushbox.users() == [str(anna.id)] and pushbox.sent[0].title == "Demà tens assaig"
    # a second run repeats nothing
    send_rehearsal_reminders(db, mailbox, TODAY, pushbox)
    assert len(pushbox.sent) == 1


def test_a_member_with_only_one_channel_on_gets_only_that_one_exactly_once(db):
    from tests.helpers import FakePush

    mailbox, pushbox = FakeMailbox(), FakePush()
    day = add_rehearsal(db, TOMORROW)
    push_only = add_profile(db, "PushOnly", notify_rehearsals=False)
    email_only = add_profile(db, "EmailOnly", push_rehearsals=False)
    sign(db, day, push_only)
    sign(db, day, email_only)
    for _ in range(2):
        send_rehearsal_reminders(db, mailbox, TODAY, pushbox)
    assert mailbox.to() == [email_only.email]
    assert pushbox.users() == [str(push_only.id)]


def test_reminders_without_a_push_sender_do_not_use_up_the_push(db):
    from tests.helpers import FakePush

    day = add_rehearsal(db, TOMORROW)
    anna = add_profile(db, "Anna")
    sign(db, day, anna)
    send_rehearsal_reminders(db, FakeMailbox(), TODAY)  # push not available this time
    pushbox = FakePush()
    send_rehearsal_reminders(db, FakeMailbox(), TODAY, pushbox)
    assert pushbox.users() == [str(anna.id)]
