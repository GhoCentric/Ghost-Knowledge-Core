using System.Collections.Generic;
using System.Threading.Tasks;
using GhoCentric.GhostKnowledge;
using UnityEngine;

public sealed class PlazaWitnessExample : MonoBehaviour
{
    [SerializeField]
    private string endpoint = "http://127.0.0.1:8765/command";

    private async void Start()
    {
        try
        {
            await RunExample();
        }
        catch (System.Exception ex)
        {
            Debug.LogException(ex);
        }
    }

    private async Task RunExample()
    {
        var ghost = new GhostKnowledgeClient(
            new HttpGhostTransport(endpoint));

        await ghost.FactAsync(
            "fight_001",
            "player",
            "fought_at",
            "plaza");

        await ghost.ObserveAsync(
            "witness_a",
            "fight_001",
            new Dictionary<string, object>
            {
                ["shirt"] = "blue",
                ["face_seen"] = true
            });

        await ghost.ReportCurrentFactAsync(
            "witness_a",
            "officer_a",
            "fight_001");

        var officerA = await ghost.ViewAsync("officer_a");
        var officerB = await ghost.ViewAsync("officer_b");

        Debug.Log($"Officer A: {officerA}");
        Debug.Log($"Officer B: {officerB}");
    }
}
