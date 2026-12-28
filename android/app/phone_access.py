"""What only the phone app can do: read SMS and WhatsApp notifications, and set real reminders.
The phone asks the user first. connect.py uses this, and on a computer this file is not there."""
import json

from com.chaquo.python import Python
from java import jclass

PhoneData = jclass("app.unstuck.PhoneData")
context = Python.getPlatform().getApplication()


def messages(days, most):
    """SMS and WhatsApp messages of the last days: who, text, when (thousandths of a second) and where."""
    return json.loads(PhoneData.messages(context, days, most))


def remind(events):
    """events is a list of (when in thousandths of a second, title). It replaces the earlier ones."""
    PhoneData.remind(context, json.dumps(events))
