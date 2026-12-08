// Node-RED instellingen voor dit project. Wat hier niet staat, gebruikt de
// standaardwaarde van Node-RED. Alle opties:
// https://nodered.org/docs/user-guide/runtime/configuration
module.exports = {
    // Vaste bestandsnaam (anders hangt die af van de hostname van de container)
    // en leesbaar opgemaakt, zodat wijzigingen duidelijk zijn in Git.
    flowFile: 'flows.json',
    flowFilePretty: true,

    // De flow bevat geen wachtwoorden; niet versleutelen voorkomt de
    // waarschuwing over een "system-generated key" bij het opstarten.
    credentialSecret: false,

    // Geen pop-ups (update-check, rondleiding) bij het eerste bezoek aan de editor.
    telemetry: { enabled: false },
    editorTheme: {
        tours: false,
        projects: { enabled: false }
    }
};
