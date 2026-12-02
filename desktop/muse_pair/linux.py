"""Advertise with an idle Linux HCI controller. Never stop BlueZ or reset a busy radio."""
import asyncio
import uuid

SERVICE = "7fdd3d1c-38ea-46cf-8b46-314ecf5f240c"
RX = "4d593029-28a2-4a6e-a1f0-3c2d5e8f9b01"
TX = "d75dc4ca-7b2b-4e9c-8f0a-1d2e3f4a5b6c"


async def run(name, reader, writer, index, report):
    from bumble import device, hci, transport
    from bumble.att import Attribute, AttributeValue
    from bumble.core import AdvertisingData as AD
    from bumble.gatt import Characteristic as C, Service
    from .bridge import notifications, receive

    async with await transport.open_transport(f"hci-socket:{index}") as io:
        radio = device.Device.with_hci(name, hci.Address.generate_static_address(), io.source, io.sink)
        primary = None

        def write(connection, data):
            if connection is primary:
                receive(writer, bytes(data), connection.att_mtu)

        rx = C(RX, C.Properties.WRITE | C.Properties.WRITE_WITHOUT_RESPONSE,
               Attribute.Permissions.WRITEABLE, AttributeValue(write=write))
        tx = C(TX, C.Properties.READ | C.Properties.NOTIFY, Attribute.Permissions.READABLE, b"")
        radio.add_service(Service(SERVICE, [rx, tx]))

        def connected(connection):
            nonlocal primary
            if primary is not None:
                asyncio.create_task(connection.disconnect())
                return
            primary = connection

            def disconnected(*_):
                nonlocal primary
                primary = None
                if not writer.is_closing():
                    writer.write(b"\0\0")
            connection.on("disconnection", disconnected)

        radio.on("connection", connected)
        await asyncio.wait_for(radio.power_on(), 15)
        advertisement = AD([(AD.FLAGS, b"\x06"),
                            (AD.COMPLETE_LIST_OF_128_BIT_SERVICE_CLASS_UUIDS, uuid.UUID(SERVICE).bytes[::-1]),
                            (AD.MANUFACTURER_SPECIFIC_DATA, bytes.fromhex("ffff00"))])
        response = AD([(AD.COMPLETE_LOCAL_NAME, name.encode("ascii"))])
        await radio.start_advertising(advertising_data=bytes(advertisement),
                                      scan_response_data=bytes(response), auto_restart=True)
        report("Bluetooth advertising started.")
        try:
            async for packet in notifications(reader):
                if primary is None:
                    continue
                if packet:
                    await radio.notify_subscriber(primary, tx, packet)
                    await asyncio.sleep(.04)
                else:
                    await primary.disconnect()
        finally:
            await radio.stop_advertising()
