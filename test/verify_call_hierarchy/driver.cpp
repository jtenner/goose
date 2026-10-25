// Focused Finding 3 checker. No source substitutions, sleeps, or reader thread.
#define main goose_original_main
#include "../../src/main.cpp"
#undef main

using namespace goose;

static void Require(bool condition, const char *message) {
    if (!condition) throw runtime_error(message);
}

static void Handle(Server &server, const string &method, const string &params, int id = 0) {
    JsonOut j;
    j.BeginObject();
    j.Member("jsonrpc", "2.0");
    j.Member("method", method);
    if (id) j.Member("id", id);
    j.Key("params");
    j.Raw(params);
    j.EndObject();
    Message m;
    m.json = ParseJson(j.s);
    m.method = method;
    if (id) m.id = to_string(id);
    Require(server.Handle(m), "Handle unexpectedly stopped");
}

static string OpenParams(const string &uri, const string &text) {
    JsonOut j;
    j.BeginObject();
    j.Key("textDocument");
    j.BeginObject();
    j.Member("uri", uri);
    j.Member("languageId", "goose");
    j.Member("version", 1);
    j.Member("text", text);
    j.EndObject();
    j.EndObject();
    return j.s;
}

static string Position(const string &uri, int line) {
    JsonOut j;
    j.BeginObject();
    j.Key("textDocument");
    j.BeginObject();
    j.Member("uri", uri);
    j.EndObject();
    j.Key("position");
    j.BeginObject();
    j.Member("line", line);
    j.Member("character", 3);
    j.EndObject();
    j.EndObject();
    return j.s;
}

static string Item(Server &server, const string &uri, int line) {
    JsonOut prepared;
    Require(PrepareCallHierarchy(server.ws, ParseJson(Position(uri, line)), prepared),
            "cannot prepare item");
    auto items = ParseJson(prepared.s);
    Require(items.kind == Json::ARRAY && items.arr.size() == 1, "expected one prepared item");
    // Keep the actual serialized item, without inventing its fields.
    return "{\"item\":" + prepared.s.substr(1, prepared.s.size() - 2) + "}";
}

int main(int argc, char **argv) {
    try {
        Require(argc == 3, "usage: checker STDLIB FIXTURE");
        package_nofetch = true;
        Server server(ExePath(argv[0]), argv[1]);
        const auto uri = UriOfPath(CanonicalPath(argv[2]));
        const string before = "fn a() -> i64 { 1 }\n"
                              "fn b() -> i64 { 2 }\n"
                              "fn caller() -> i64 { a() }\n";
        const string after = "fn a() -> i64 { 1 }\n"
                             "fn b() -> i64 { 2 }\n"
                             "fn caller() -> i64 { b() }\n";
        Handle(server, "initialize", "{\"capabilities\":{}}", 1);
        Handle(server, "textDocument/didOpen", OpenParams(uri, before));
        // This real document request must establish the initial analysis.
        Handle(server, "textDocument/prepareCallHierarchy", Position(uri, 2), 2);
        auto root = server.ws.FindRoot(PathKey(argv[2]));
        Require(root && root->analysis && !root->dirty, "initial analysis is absent or dirty");
        auto old = root->analysis.get();
        const auto caller = Item(server, uri, 2);
        const auto a = Item(server, uri, 0);
        const auto b = Item(server, uri, 1);
        Handle(server, "callHierarchy/outgoingCalls", caller, 3);
        Handle(server, "callHierarchy/incomingCalls", a, 4);
        Handle(server, "callHierarchy/incomingCalls", b, 5);

        JsonOut change;
        change.BeginObject();
        change.Key("textDocument");
        change.BeginObject();
        change.Member("uri", uri);
        change.Member("version", 2);
        change.EndObject();
        change.Key("contentChanges");
        change.BeginArray();
        change.BeginObject();
        change.Member("text", after);
        change.EndObject();
        change.EndArray();
        change.EndObject();
        Handle(server, "textDocument/didChange", change.s);
        Require(root->dirty && root->analysis.get() == old, "change did not retain dirty analysis");
        Require(server.ws.open.at(PathKey(argv[2])).text == after, "buffer did not change");
        // These are adjacent queued-message handler calls, before AnalyzeDue.
        // They neither depend on the debounce duration nor measure it.
        Handle(server, "callHierarchy/outgoingCalls", caller, 6);
        Handle(server, "callHierarchy/incomingCalls", a, 7);
        Handle(server, "callHierarchy/incomingCalls", b, 8);
        fprintf(stderr, "after hierarchy requests: dirty=%d; retained_analysis=%d\n",
                root->dirty, root->analysis.get() == old);

        // A supported document request provides a fresh-analysis control.
        Handle(server, "textDocument/prepareCallHierarchy", Position(uri, 2), 9);
        Require(!root->dirty && root->analysis.get() != old, "control did not replace analysis");
        Handle(server, "callHierarchy/outgoingCalls", caller, 10);
        Handle(server, "callHierarchy/incomingCalls", a, 11);
        Handle(server, "callHierarchy/incomingCalls", b, 12);
        fprintf(stderr, "after document request: dirty=%d; retained_analysis=%d\n",
                root->dirty, root->analysis.get() == old);
        return 0;
    } catch (const exception &e) {
        fprintf(stderr, "checker setup failed: %s\n", e.what());
        return 2;
    }
}
