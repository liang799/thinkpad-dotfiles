"""BlueZ agent for pairing initiated from the Bluetooth popup."""

import asyncio

from dbus_fast.errors import DBusError
from dbus_fast.service import ServiceInterface, dbus_method

from services import bluetooth_state as bt


class PairingAgent(ServiceInterface):
    """Only handle requests for the device the user selected on this bus."""

    def __init__(self, prompt):
        super().__init__("org.bluez.Agent1")
        self.prompt = prompt
        self.device = None
        self.reply = None

    def check_device(self, device):
        if device != self.device or self.reply is not None:
            raise DBusError("org.bluez.Error.Rejected", "No matching pairing request")

    async def ask(self, device, question, code=""):
        self.check_device(device)
        future = self.reply = asyncio.get_running_loop().create_future()
        self.prompt(question, code)
        result = await future
        if result is None:
            raise DBusError("org.bluez.Error.Rejected", "Pairing declined")
        return result

    def answer(self, result=None):
        if self.reply is not None and not self.reply.done():
            self.reply.set_result(result)
        self.reply = None
        self.prompt(None)

    @dbus_method()
    async def RequestConfirmation(self, device: "o", passkey: "u"):
        await self.ask(device, bt.Question.MATCH, f"{passkey:06d}")

    @dbus_method()
    async def RequestAuthorization(self, device: "o"):
        await self.ask(device, bt.Question.PAIR)

    @dbus_method()
    async def AuthorizeService(self, device: "o", uuid: "s"):
        await self.ask(device, bt.Question.SERVICE)

    @dbus_method()
    async def RequestPinCode(self, device: "o") -> "s":
        return await self.ask(device, bt.Question.PIN)

    @dbus_method()
    async def RequestPasskey(self, device: "o") -> "u":
        return int(await self.ask(device, bt.Question.PASSKEY))

    @dbus_method()
    def DisplayPasskey(self, device: "o", passkey: "u", entered: "q"):
        self.check_device(device)
        self.prompt(bt.Question.DISPLAY, f"{passkey:06d}")

    @dbus_method()
    def DisplayPinCode(self, device: "o", pincode: "s"):
        self.check_device(device)
        self.prompt(bt.Question.DISPLAY, pincode)

    @dbus_method()
    def Cancel(self):
        self.answer()

    @dbus_method()
    def Release(self):
        self.device = None
        self.answer()
