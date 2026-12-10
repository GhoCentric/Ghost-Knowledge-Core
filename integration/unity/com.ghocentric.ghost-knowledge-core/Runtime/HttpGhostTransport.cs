using System;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using Newtonsoft.Json.Linq;
using UnityEngine.Networking;

namespace GhoCentric.GhostKnowledge
{
    public sealed class HttpGhostTransport : IGhostTransport
    {
        private readonly string endpoint;

        public HttpGhostTransport(string endpoint)
        {
            if (string.IsNullOrWhiteSpace(endpoint))
                throw new ArgumentException("Endpoint is required.", nameof(endpoint));

            this.endpoint = endpoint;
        }

        public async Task<JObject> SendAsync(
            JObject command,
            CancellationToken cancellationToken = default)
        {
            if (command == null)
                throw new ArgumentNullException(nameof(command));

            byte[] body = Encoding.UTF8.GetBytes(
                command.ToString(Newtonsoft.Json.Formatting.None));

            using var request = new UnityWebRequest(
                endpoint,
                UnityWebRequest.kHttpVerbPOST);

            request.uploadHandler = new UploadHandlerRaw(body);
            request.downloadHandler = new DownloadHandlerBuffer();
            request.SetRequestHeader("Content-Type", "application/json");

            var operation = request.SendWebRequest();

            while (!operation.isDone)
            {
                cancellationToken.ThrowIfCancellationRequested();
                await Task.Yield();
            }

            cancellationToken.ThrowIfCancellationRequested();

            if (request.result != UnityWebRequest.Result.Success)
            {
                throw new InvalidOperationException(
                    $"Ghost transport failed: {request.responseCode} {request.error}");
            }

            JObject envelope = JObject.Parse(request.downloadHandler.text);

            if (envelope.Value<bool?>("ok") != true)
            {
                JObject error = envelope["error"] as JObject;
                string type = error?.Value<string>("type") ?? "GhostError";
                string message = error?.Value<string>("message") ?? "Unknown Ghost error.";
                throw new InvalidOperationException($"{type}: {message}");
            }

            return envelope["result"] as JObject
                ?? throw new InvalidOperationException(
                    "Ghost response did not contain an object result.");
        }
    }
}
