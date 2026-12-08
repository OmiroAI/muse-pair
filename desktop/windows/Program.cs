using System.Text.Json;
using System.Text.RegularExpressions;
using Windows.Devices.Bluetooth;
using Windows.Devices.Bluetooth.GenericAttributeProfile;
using Windows.Storage.Streams;

internal static class Program
{
    static readonly Guid ServiceId = new("7fdd3d1c-38ea-46cf-8b46-314ecf5f240c");
    static readonly Guid RxId = new("4d593029-28a2-4a6e-a1f0-3c2d5e8f9b01");
    static readonly Guid TxId = new("d75dc4ca-7b2b-4e9c-8f0a-1d2e3f4a5b6c");
    static readonly object Gate = new();
    static string? central;
    static long generation;
    static bool closing;
    // GATT can stay advertised while the phone verifies the grant or starts a new exchange.
    static void ResetCentral()
    {
        lock (Gate)
        {
            if (central == null) return;
            central = null;
            generation++;
            Emit(new { @event = "disconnect" });
        }
    }
    static void Emit(object value)
    {
        lock (Gate) { Console.WriteLine(JsonSerializer.Serialize(value)); Console.Out.Flush(); }
    }
    static async Task<int> Main(string[] args)
    {
        if (args.Length != 1 || !Regex.IsMatch(args[0], "^MuseGadget[0-9A-F]{6}$")) return 2;
        GattServiceProvider? service = null;
        try
        {
            var adapter = await BluetoothAdapter.GetDefaultAsync();
            if (adapter == null || !adapter.IsPeripheralRoleSupported)
                throw new InvalidOperationException("Bluetooth peripheral mode unavailable");
            var result = await GattServiceProvider.CreateAsync(ServiceId);
            if (result.Error != BluetoothError.Success) throw new InvalidOperationException();
            service = result.ServiceProvider;
            var rx = await service.Service.CreateCharacteristicAsync(RxId, new GattLocalCharacteristicParameters {
                CharacteristicProperties = GattCharacteristicProperties.Write | GattCharacteristicProperties.WriteWithoutResponse,
                WriteProtectionLevel = GattProtectionLevel.Plain });
            var tx = await service.Service.CreateCharacteristicAsync(TxId, new GattLocalCharacteristicParameters {
                CharacteristicProperties = GattCharacteristicProperties.Read | GattCharacteristicProperties.Notify,
                ReadProtectionLevel = GattProtectionLevel.Plain, StaticValue = new DataWriter().DetachBuffer() });
            if (rx.Error != BluetoothError.Success || tx.Error != BluetoothError.Success) throw new InvalidOperationException();
            rx.Characteristic.WriteRequested += Receive;
            tx.Characteristic.SubscribedClientsChanged += (sender, _) => {
                lock (Gate)
                {
                    if (central != null && !sender.SubscribedClients.Any(c => c.Session.DeviceId.Id == central))
                    {
                        ResetCentral();
                    }
                }
            };
            var ready = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
            service.AdvertisementStatusChanged += (_, state) => {
                if (state.Status == GattServiceProviderAdvertisementStatus.Started) ready.TrySetResult();
                else if (state.Status == GattServiceProviderAdvertisementStatus.Aborted) ready.TrySetException(new InvalidOperationException());
            };
            service.StartAdvertising(new GattServiceProviderAdvertisingParameters { IsConnectable = true, IsDiscoverable = true });
            await ready.Task.WaitAsync(TimeSpan.FromSeconds(15));
            Emit(new { @event = "ready", name = args[0] });
            while (await Console.In.ReadLineAsync() is string line)
            {
                if (line.Length > 2048) throw new InvalidDataException();
                using var msg = JsonDocument.Parse(line);
                var op = msg.RootElement.GetProperty("op").GetString();
                if (op == "stop") break;
                if (op == "disconnect")
                {
                    ResetCentral();
                    continue;
                }
                if (op != "notify") throw new InvalidDataException();
                var packet = msg.RootElement.GetProperty("data").GetBytesFromBase64();
                if (packet.Length is 0 or > 512) throw new InvalidDataException();
                string? id;
                long exchange;
                lock (Gate) { id = central; exchange = generation; }
                if (id == null) continue;
                var client = tx.Characteristic.SubscribedClients.FirstOrDefault(c => c.Session.DeviceId.Id == id);
                if (client == null) continue;
                using var writer = new DataWriter();
                writer.WriteBytes(packet);
                var sent = await tx.Characteristic.NotifyValueAsync(writer.DetachBuffer(), client);
                if (sent.Status != GattCommunicationStatus.Success)
                {
                    lock (Gate)
                    {
                        if (generation != exchange) continue;
                        if (sent.Status == GattCommunicationStatus.Unreachable ||
                            !tx.Characteristic.SubscribedClients.Any(c => c.Session.DeviceId.Id == id))
                        {
                            ResetCentral();
                            continue;
                        }
                    }
                    throw new IOException();
                }
            }
            return 0;
        }
        catch (Exception)
        {
            Emit(new { @event = "error", message = "Windows Bluetooth could not start or maintain the gadget service." });
            return 1;
        }
        finally
        {
            lock (Gate) closing = true;
            service?.StopAdvertising();
        }
    }
    static async void Receive(GattLocalCharacteristic sender, GattWriteRequestedEventArgs args)
    {
        var deferral = args.GetDeferral();
        try
        {
            var request = await args.GetRequestAsync();
            if (request == null) return;
            using var data = DataReader.FromBuffer(request.Value);
            var count = data.UnconsumedBufferLength;
            lock (Gate)
            {
                var id = args.Session.DeviceId.Id;
                if (closing || (central != null && central != id) || count is 0 or > 512)
                {
                    if (request.Option == GattWriteOption.WriteWithResponse) request.RespondWithProtocolError(0x0e);
                    return;
                }
                central = id;
                byte[] bytes = new byte[count];
                data.ReadBytes(bytes);
                Emit(new { @event = "mtu", value = (int)args.Session.MaxPduSize });
                Emit(new { @event = "write", data = Convert.ToBase64String(bytes) });
                if (request.Option == GattWriteOption.WriteWithResponse) request.Respond();
            }
        }
        catch (Exception) { Emit(new { @event = "error", message = "Bluetooth write failed." }); }
        finally { deferral.Complete(); }
    }
}
