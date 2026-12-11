using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using Newtonsoft.Json.Linq;
using NUnit.Framework;

namespace GhoCentric.GhostKnowledge.Tests
{
    public sealed class GhostKnowledgeClientTests
    {
        private sealed class RecordingTransport : IGhostTransport
        {
            public JObject LastCommand { get; private set; }
            public CancellationToken LastToken { get; private set; }

            public Task<JObject> SendAsync(
                JObject command,
                CancellationToken cancellationToken = default)
            {
                LastCommand = (JObject)command.DeepClone();
                LastToken = cancellationToken;
                return Task.FromResult(new JObject { ["accepted"] = true });
            }
        }

        [Test]
        public void ConstructorRejectsNullTransport()
        {
            Assert.Throws<ArgumentNullException>(
                () => new GhostKnowledgeClient(null));
        }

        [Test]
        public void FactAsyncEmitsExactContract()
        {
            var transport = new RecordingTransport();
            var client = new GhostKnowledgeClient(transport);

            JObject result = client.FactAsync(
                "fight_001",
                "player",
                "fought_at",
                "plaza").GetAwaiter().GetResult();

            Assert.That(result.Value<bool>("accepted"), Is.True);
            Assert.That(
                transport.LastCommand,
                Is.EqualTo(
                    new JObject
                    {
                        ["op"] = "fact",
                        ["fact_id"] = "fight_001",
                        ["subject"] = "player",
                        ["predicate"] = "fought_at",
                        ["value"] = "plaza"
                    }));
        }

        [Test]
        public void FactAsyncPreservesNullValue()
        {
            var transport = new RecordingTransport();
            var client = new GhostKnowledgeClient(transport);

            client.FactAsync(
                "f1",
                "subject",
                "predicate",
                null).GetAwaiter().GetResult();

            Assert.That(
                transport.LastCommand["value"].Type,
                Is.EqualTo(JTokenType.Null));
        }

        [Test]
        public void ObserveAsyncEmitsDictionaryDetails()
        {
            var transport = new RecordingTransport();
            var client = new GhostKnowledgeClient(transport);

            client.ObserveAsync(
                "witness_a",
                "fight_001",
                new Dictionary<string, object>
                {
                    ["shirt"] = "blue",
                    ["face_seen"] = true
                }).GetAwaiter().GetResult();

            Assert.That(
                transport.LastCommand,
                Is.EqualTo(
                    new JObject
                    {
                        ["op"] = "observe",
                        ["actor"] = "witness_a",
                        ["fact_id"] = "fight_001",
                        ["details"] = new JObject
                        {
                            ["shirt"] = "blue",
                            ["face_seen"] = true
                        }
                    }));
        }

        [Test]
        public void ObserveAsyncRejectsNullDetails()
        {
            var client = new GhostKnowledgeClient(new RecordingTransport());

            Assert.Throws<ArgumentNullException>(
                () => client.ObserveAsync(
                    "witness_a",
                    "fight_001",
                    null));
        }

        [Test]
        public void ReportCurrentFactDoesNotExposeSourceId()
        {
            var transport = new RecordingTransport();
            var client = new GhostKnowledgeClient(transport);

            client.ReportCurrentFactAsync(
                "witness_a",
                "dispatch",
                "fight_001").GetAwaiter().GetResult();

            Assert.That(
                transport.LastCommand,
                Is.EqualTo(
                    new JObject
                    {
                        ["op"] = "report_current_fact",
                        ["speaker"] = "witness_a",
                        ["listener"] = "dispatch",
                        ["fact_id"] = "fight_001"
                    }));
            Assert.That(transport.LastCommand["source_id"], Is.Null);
        }

        [Test]
        public void RecordsForFactEmitsExactContract()
        {
            var transport = new RecordingTransport();
            var client = new GhostKnowledgeClient(transport);

            client.RecordsForFactAsync(
                "officer_a",
                "fight_001").GetAwaiter().GetResult();

            Assert.That(
                transport.LastCommand,
                Is.EqualTo(
                    new JObject
                    {
                        ["op"] = "records_for_fact",
                        ["actor"] = "officer_a",
                        ["fact_id"] = "fight_001"
                    }));
        }

        [Test]
        public void ViewDefaultsToCurrentOnlyAndCanRequestHistory()
        {
            var transport = new RecordingTransport();
            var client = new GhostKnowledgeClient(transport);

            client.ViewAsync("officer_a").GetAwaiter().GetResult();
            Assert.That(
                transport.LastCommand.Value<bool>("current_only"),
                Is.True);

            client.ViewAsync("officer_a", false).GetAwaiter().GetResult();
            Assert.That(
                transport.LastCommand.Value<bool>("current_only"),
                Is.False);
        }

        [Test]
        public void CancellationTokenFlowsToTransport()
        {
            var transport = new RecordingTransport();
            var client = new GhostKnowledgeClient(transport);
            using var source = new CancellationTokenSource();

            client.ViewAsync(
                "officer_a",
                true,
                source.Token).GetAwaiter().GetResult();

            Assert.That(
                transport.LastToken,
                Is.EqualTo(source.Token));
        }

        [TestCase("")]
        [TestCase(" ")]
        public void HttpTransportRejectsBlankEndpoint(string endpoint)
        {
            Assert.Throws<ArgumentException>(
                () => new HttpGhostTransport(endpoint));
        }

        [Test]
        public void HttpTransportRejectsNullCommandBeforeNetworkUse()
        {
            var transport = new HttpGhostTransport(
                "http://127.0.0.1:8765/command");

            Assert.ThrowsAsync<ArgumentNullException>(
                async () => await transport.SendAsync(null));
        }
    }
}
