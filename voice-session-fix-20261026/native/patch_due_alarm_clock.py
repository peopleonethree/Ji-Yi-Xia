"""Patch the decoded scheduler used by the APK build."""

import argparse
from pathlib import Path


ARM = ".method private static arm(Landroid/content/Context;IJLjava/lang/String;ILjava/lang/String;J)V\n"
EXACT = "    invoke-virtual {v2, v4, p2, p3, v3}, Landroid/app/AlarmManager;->setExactAndAllowWhileIdle(IJLandroid/app/PendingIntent;)V"
DEADLINE_CLOCK = """\
    # Offset zero is the user-selected deadline, including each extra reminder.
    if-nez p5, :exact_advance_reminder

    new-instance v5, Landroid/content/Intent;
    const-class v6, Lcom/todaytodo/app/MainActivity;
    invoke-direct {v5, p0, v6}, Landroid/content/Intent;-><init>(Landroid/content/Context;Ljava/lang/Class;)V
    const-string v6, "com.todaytodo.app.action.SHOW_ALARM"
    invoke-virtual {v5, v6}, Landroid/content/Intent;->setAction(Ljava/lang/String;)Landroid/content/Intent;
    move-result-object v5
    const/high16 v6, 0x4000000
    invoke-static {p0, p1, v5, v6}, Landroid/app/PendingIntent;->getActivity(Landroid/content/Context;ILandroid/content/Intent;I)Landroid/app/PendingIntent;
    move-result-object v5

    new-instance v6, Landroid/app/AlarmManager$AlarmClockInfo;
    invoke-direct {v6, v0, v1, v5}, Landroid/app/AlarmManager$AlarmClockInfo;-><init>(JLandroid/app/PendingIntent;)V
    invoke-virtual {v2, v6, v3}, Landroid/app/AlarmManager;->setAlarmClock(Landroid/app/AlarmManager$AlarmClockInfo;Landroid/app/PendingIntent;)V
    goto :goto_0

    :exact_advance_reminder
"""


def patch(source: str) -> str:
    before, start, rest = source.partition(ARM)
    arm, end, after = rest.partition(".end method")
    if not start or not end or arm.count(EXACT) != 1 or ":exact_advance_reminder" in arm:
        raise ValueError("Unexpected ReminderScheduler.arm; review the decoded input")
    return before + start + arm.replace(EXACT, DEADLINE_CLOCK + EXACT, 1) + end + after


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scheduler", type=Path)
    args = parser.parse_args()
    args.scheduler.write_text(patch(args.scheduler.read_text(encoding="utf-8")), encoding="utf-8")
