using System.Collections.Concurrent;
using System.Net.Http.Json;
using System.Text;
using System.Text.Json;
using MQTTnet;
using MQTTnet.Client;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSingleton<TelemetryStore>();
builder.Services.AddHostedService<MqttIngestService>();
builder.Services.AddHttpClient("anomaly");

var app = builder.Build();
app.UseDefaultFiles();
app.UseStaticFiles();

app.MapGet("/api/health", () => Results.Ok(new { ok = true }));
app.MapGet("/api/latest", (TelemetryStore store) => Results.Ok(store.Latest()));
app.MapGet("/api/history", (TelemetryStore store) => Results.Ok(store.History()));
app.MapPost("/api/ingest", (TelemetrySample sample, TelemetryStore store) =>
{
    store.Add(sample);
    return Results.Accepted();
});

app.Run();

public sealed record TelemetrySample(
    string Device,
    double VoltageV,
    double CurrentA,
    double CurrentB,
    double PowerW,
    double PowerBW,
    double EnergyWh,
    double PowerFactor,
    double FrequencyHz,
    long UptimeMs);

public sealed class TelemetryStore
{
    private readonly ConcurrentQueue<TelemetrySample> history = new();
    private TelemetrySample? latest;

    public void Add(TelemetrySample sample)
    {
        latest = sample;
        history.Enqueue(sample);
        while (history.Count > 600 && history.TryDequeue(out _))
        {
        }
    }

    public TelemetrySample? Latest() => latest;
    public IReadOnlyList<TelemetrySample> History() => history.ToArray();
}

public sealed class MqttIngestService : BackgroundService
{
    private readonly TelemetryStore store;
    private readonly IHttpClientFactory http;
    private readonly ILogger<MqttIngestService> log;
    private readonly IConfiguration config;

    public MqttIngestService(TelemetryStore store, IHttpClientFactory http, ILogger<MqttIngestService> log, IConfiguration config)
    {
        this.store = store;
        this.http = http;
        this.log = log;
        this.config = config;
    }

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        var host = config["MQTT_HOST"] ?? "127.0.0.1";
        var port = int.TryParse(config["MQTT_PORT"], out var p) ? p : 1883;
        var factory = new MqttFactory();
        using var client = factory.CreateMqttClient();
        client.ApplicationMessageReceivedAsync += async e =>
        {
            try
            {
                var json = Encoding.UTF8.GetString(e.ApplicationMessage.PayloadSegment);
                var sample = JsonSerializer.Deserialize<TelemetrySample>(json, new JsonSerializerOptions
                {
                    PropertyNameCaseInsensitive = true,
                    PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower
                });
                if (sample is null)
                {
                    return;
                }
                store.Add(sample);
                await MaybeAlert(sample, stoppingToken);
            }
            catch (Exception ex)
            {
                log.LogWarning(ex, "Failed to ingest MQTT payload");
            }
        };

        while (!stoppingToken.IsCancellationRequested)
        {
            try
            {
                var options = new MqttClientOptionsBuilder()
                    .WithTcpServer(host, port)
                    .WithClientId("rack-power-dashboard")
                    .Build();
                await client.ConnectAsync(options, stoppingToken);
                await client.SubscribeAsync("rack-power/+/telemetry", cancellationToken: stoppingToken);
                log.LogInformation("Subscribed to rack-power/+/telemetry on {Host}:{Port}", host, port);
                await Task.Delay(Timeout.Infinite, stoppingToken);
            }
            catch (OperationCanceledException)
            {
                break;
            }
            catch (Exception ex)
            {
                log.LogWarning(ex, "MQTT broker unavailable; retrying");
                await Task.Delay(TimeSpan.FromSeconds(5), stoppingToken);
            }
        }
    }

    private async Task MaybeAlert(TelemetrySample sample, CancellationToken ct)
    {
        var powerLimit = config.GetValue("ALERT_POWER_W", 3500.0);
        var pfLimit = config.GetValue("ALERT_PF_MIN", 0.70);
        string? reason = null;
        if (sample.PowerW > powerLimit)
        {
            reason = $"power {sample.PowerW:F0} W exceeds {powerLimit:F0} W";
        }
        else if (sample.CurrentA > 1 && Math.Abs(sample.PowerFactor) < pfLimit)
        {
            reason = $"power factor {sample.PowerFactor:F2} below {pfLimit:F2}";
        }
        if (reason is null)
        {
            return;
        }

        var hook = config["ANOMALY_WEBHOOK"];
        log.LogWarning("Anomaly on {Device}: {Reason}", sample.Device, reason);
        if (string.IsNullOrWhiteSpace(hook))
        {
            return;
        }

        var client = http.CreateClient("anomaly");
        await client.PostAsJsonAsync(hook, new
        {
            source = "rack-power-monitor",
            device = sample.Device,
            reason,
            sample
        }, ct);
    }
}
