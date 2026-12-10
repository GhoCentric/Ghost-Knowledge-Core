using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using Newtonsoft.Json.Linq;

namespace GhoCentric.GhostKnowledge
{
    public sealed class GhostKnowledgeClient
    {
        private readonly IGhostTransport transport;

        public GhostKnowledgeClient(IGhostTransport transport)
        {
            this.transport = transport
                ?? throw new ArgumentNullException(nameof(transport));
        }

        public Task<JObject> FactAsync(
            string factId,
            string subject,
            string predicate,
            object value,
            CancellationToken cancellationToken = default)
        {
            return transport.SendAsync(
                new JObject
                {
                    ["op"] = "fact",
                    ["fact_id"] = factId,
                    ["subject"] = subject,
                    ["predicate"] = predicate,
                    ["value"] = value == null
                        ? JValue.CreateNull()
                        : JToken.FromObject(value)
                },
                cancellationToken);
        }

        public Task<JObject> ObserveAsync(
            string actor,
            string factId,
            IDictionary<string, object> details,
            CancellationToken cancellationToken = default)
        {
            if (details == null)
                throw new ArgumentNullException(nameof(details));

            return transport.SendAsync(
                new JObject
                {
                    ["op"] = "observe",
                    ["actor"] = actor,
                    ["fact_id"] = factId,
                    ["details"] = JObject.FromObject(details)
                },
                cancellationToken);
        }

        public Task<JObject> ReportCurrentFactAsync(
            string speaker,
            string listener,
            string factId,
            CancellationToken cancellationToken = default)
        {
            return transport.SendAsync(
                new JObject
                {
                    ["op"] = "report_current_fact",
                    ["speaker"] = speaker,
                    ["listener"] = listener,
                    ["fact_id"] = factId
                },
                cancellationToken);
        }

        public Task<JObject> RecordsForFactAsync(
            string actor,
            string factId,
            CancellationToken cancellationToken = default)
        {
            return transport.SendAsync(
                new JObject
                {
                    ["op"] = "records_for_fact",
                    ["actor"] = actor,
                    ["fact_id"] = factId
                },
                cancellationToken);
        }

        public Task<JObject> ViewAsync(
            string actor,
            bool currentOnly = true,
            CancellationToken cancellationToken = default)
        {
            return transport.SendAsync(
                new JObject
                {
                    ["op"] = "view",
                    ["actor"] = actor,
                    ["current_only"] = currentOnly
                },
                cancellationToken);
        }
    }
}
