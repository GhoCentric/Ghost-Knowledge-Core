using System.Threading;
using System.Threading.Tasks;
using Newtonsoft.Json.Linq;

namespace GhoCentric.GhostKnowledge
{
    public interface IGhostTransport
    {
        Task<JObject> SendAsync(JObject command, CancellationToken cancellationToken = default);
    }
}
