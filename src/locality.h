// Goose declarations shared by native emission and placement.
#pragma once

namespace goose {

struct LocalityPlacement {
    int64_t order = INT64_MAX;
    uint64_t alignment = 1;
    int64_t residue = -1, offset = -1;
};

struct LocalityMember {
    string name, signature, symbol;
    LocalityPlacement placement;
};

struct LocalityGroup {
    string name, symbol, c;
    Line line;
    uint64_t cacheline = 64, page = 0, budget = 0;
    vector<FnSpec *> functions;
    vector<VarDecl *> globals;
    map<string, LocalityMember> members;
    set<string> imports;
    vector<pair<uint64_t, uint64_t>> slots;
};

struct LocalityProgram {
    Ast &ast;
    map<string, LocalityGroup> groups;
    unordered_map<const FnSpec *, const LocalityMember *> functions;
    unordered_map<const VarDef *, const LocalityMember *> globals;

    static string Encode(string_view value) {
        constexpr char hex[] = "0123456789abcdef";
        string out;
        for (unsigned char c : value) { out += hex[c >> 4]; out += hex[c & 15]; }
        return out;
    }
    static bool PowerOfTwo(uint64_t n) { return n && !(n & (n - 1)); }
    static bool Identifier(string_view name) {
        return !name.empty() && (isalpha((unsigned char)name[0]) || name[0] == '_') &&
            all_of(name.begin(), name.end(), [](unsigned char c) { return isalnum(c) || c == '_'; });
    }
    [[noreturn]] void Fail(Line line, const string &message) const {
        Diagnostic d;
        d.where = LocOf(line);
        d.message = "locality: " + message;
        d.text = ast.DiagnosticText(d);
        throw CompileError { d.text, {d} };
    }
    LocalityGroup &Group(const string &name, Line line) {
        if (name.empty() || name.size() > 64 ||
            name.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-") != string::npos)
            Fail(line, "group name must contain 1–64 ASCII letters, digits, underscores or hyphens");
        auto &g = groups[name];
        if (g.name.empty()) { g.name = name; g.symbol = "gs_lg_" + Encode(name); g.line = line; }
        return g;
    }
    const LocalityMember &Add(LocalityGroup &g, Line line, string name, string signature, bool fn) {
        auto symbol = cat(g.symbol, fn ? "_f_" : "_d_", Encode(signature));
        auto [it, fresh] = g.members.emplace(symbol, LocalityMember {std::move(name), std::move(signature), symbol, {}});
        if (!fresh) Fail(line, cat("specializations have the same placement key: ", it->second.signature));
        return it->second;
    }
    explicit LocalityProgram(Ast &a) : ast(a) {
        using D = Ast::LocalityDirective;
        for (auto &d : ast.locality_directives) {
            if (d.kind != D::Config) continue;
            auto &g = Group(d.group, d.line);
            if (g.page) Fail(d.line, "duplicate configuration of " + d.group);
            auto line = d.values[0], page = d.values[1], budget = d.values[2];
            if (line <= 0 || page <= 0 || !PowerOfTwo(line) || !PowerOfTwo(page) ||
                line > page || budget < 0 || page > (1 << 20) || budget >= INT32_MAX)
                Fail(d.line, "invalid cache line size, protection page size, or padding budget");
            g.cacheline = line; g.page = page; g.budget = budget;
        }
        for (auto sf : ast.functions) {
            if (sf->locality.empty()) continue;
            auto &g = Group(sf->locality, sf->line);
            if (sf == ast.MainFunction() || sf->isthread || sf->isbench)
                Fail(sf->line, "main, thread entries and bench entries must be outside the group");
            for (auto sp : sf->specs) {
                if (!sp->body || sp->failed) continue;
                if (sp->lexparent || !sp->fnvals.empty() || !sp->needs.empty())
                    Fail(sf->line, "captured function values and nonlocal returns cannot cross this boundary");
                string key = cat(sf->qname, "(");
                for (size_t i = 0; i < sp->argtypes.size(); i++) {
                    if (i) key += ',';
                    sp->argtypes[i]->Dump(key);
                }
                key += ')';
                // A literal argument can create a separate instantiation of
                // the same typed signature. Keep its identity independent of
                // the caller and of the specialization allocation sequence.
                for (auto &[parameter, type] : sp->bindings) {
                    Append(key, " ", parameter, "=");
                    type->Dump(key);
                }
                for (auto i : sp->litparams) Append(key, " literal-", i);
                functions[sp] = &Add(g, sf->line, string(sf->qname), key, true);
                g.functions.push_back(sp);
            }
        }
        for (auto vd : ast.globals) {
            if (vd->locality.empty()) continue;
            auto &g = Group(vd->locality, vd->line);
            if (vd->defs.size() != 1 || vd->inits.size() != 1 || vd->reusable)
                Fail(vd->line, "placed data needs one statically initialized, fixed flat value");
            auto v = vd->defs[0];
            if (!v->isvar && !v->type->cq)
                Fail(vd->line, "placed immutable data must have a const type");
            auto name = vd->ns.empty() ? string(v->name) : cat(vd->ns, "::", v->name);
            globals[v] = &Add(g, vd->line, name, name, false);
            g.globals.push_back(vd);
        }
        for (auto &d : ast.locality_directives) {
            if (d.kind == D::Config) continue;
            auto &g = Group(d.group, d.line);
            if (d.kind == D::Import) {
                if (!Identifier(d.symbol) || !g.imports.insert(d.symbol).second)
                    Fail(d.line, "invalid or duplicate native import: " + d.symbol);
            } else if (d.kind == D::Slot) {
                auto first = d.values[0], length = d.values[1];
                if (first < 0 || length <= 0 || first >= INT32_MAX || length >= INT32_MAX - first)
                    Fail(d.line, "invalid reserved slot");
                g.slots.emplace_back(first, first + length);
            } else {
                LocalityMember *member = nullptr;
                for (auto &[_, m] : g.members) {
                    if (m.name != d.symbol && m.signature != d.symbol) continue;
                    if (member) Fail(d.line, "ambiguous placement, use a specialization signature: " + d.symbol);
                    member = &m;
                }
                if (!member) Fail(d.line, "unknown member in placement: " + d.symbol);
                auto order = d.values[0], align = d.values[1], residue = d.values[2], offset = d.values[3];
                if (order < 0 || order == INT64_MAX || align <= 0 || !PowerOfTwo(align) ||
                    align > (1 << 20) || residue < -1 || offset < -1 || offset >= INT32_MAX ||
                    member->placement.order != INT64_MAX)
                    Fail(d.line, "invalid or duplicate member placement: " + d.symbol);
                member->placement = {order, (uint64_t)align, residue, offset};
            }
        }
        for (auto &[_, g] : groups) {
            if (!g.page) Fail(g.line, "missing locality_config for " + g.name);
            if (g.members.empty()) Fail(g.line, "no concrete members in " + g.name);
            sort(g.functions.begin(), g.functions.end(), [&](auto x, auto y) {
                return functions.at(x)->symbol < functions.at(y)->symbol;
            });
            sort(g.globals.begin(), g.globals.end(), [&](auto x, auto y) {
                return globals.at(x->defs[0])->symbol < globals.at(y->defs[0])->symbol;
            });
            sort(g.slots.begin(), g.slots.end());
            for (size_t i = 1; i < g.slots.size(); i++)
                if (g.slots[i].first < g.slots[i-1].second) Fail(g.line, "overlapping reserved slots in " + g.name);
            for (auto &[symbol, m] : g.members) {
                if (m.placement.alignment > g.page || m.placement.residue >= (int64_t)g.cacheline ||
                    (m.placement.residue >= 0 && symbol.starts_with(g.symbol + "_d_")))
                    Fail(g.line, "invalid alignment or entry residue for " + m.name);
            }
            for (auto sp : g.functions) ValidateBody(g, sp);
        }
        // A placed mutable symbol may be used by main. A worker reaching it
        // would need its own instance at spawn, as with ordinary GS_GL storage.
        set<FnSpec *> workers;
        function<void(Node *)> walk;
        auto require_instance = [&](FnSpec *sp) {
            if (sp && sp->body && workers.insert(sp).second) walk(sp->body);
        };
        walk = [&](Node *n) {
            NodeVars(n, [&](const VarDef *v) {
                if (v && v->isvar && globals.count(v))
                    Fail(n->line, "worker use of placed mutable data requires an explicit context parameter");
            });
            if (auto c = Is<Call>(n)) {
                require_instance(c->spec);
                for (auto sp : c->dispatch) require_instance(sp);
                for (auto [_, sp] : c->fmtspecs) require_instance(sp);
            }
            RunChildren(n, walk);
        };
        if (!globals.empty()) for (auto sf : ast.functions)
            if (sf->isthread) for (auto sp : sf->specs) require_instance(sp);
    }

    void ValidateBody(const LocalityGroup &g, FnSpec *sp) const {
        set<TypeExpr *> namedtypes;
        auto global = [&](const VarDef *v, Line line) {
            if (!v || !v->isglobal) return;
            auto it = globals.find(v);
            if (it == globals.end() || !g.members.count(it->second->symbol))
                Fail(line, cat("global ", v->name, " is outside ", g.name, "; pass an explicit context parameter"));
        };
        function<void(Node *)> walk = [&](Node *n) {
            NodeVars(n, [&](const VarDef *v) { global(v, n->line); });
            NodeNamedArrays(n, namedtypes, [&](VarDef *v, bool length) { if (length) global(v, n->line); });
            if (auto c = Is<Call>(n)) {
                auto call = [&](FnSpec *callee) {
                    if (!callee) return;
                    auto sf = callee->sf;
                    if (sf->isextern) {
                        if (sf->callback_extern)
                            Fail(c->line, "callback extern requires the main program's entry state: " +
                                              sf->cname);
                        if (!sf->dylib.empty() || !g.imports.count(sf->cname))
                            Fail(c->line, "undeclared native import: " + sf->cname);
                    } else if (sf->locality != g.name) {
                        Fail(c->line, cat("call to ", sf->qname, " crosses ", g.name,
                                         "; declare a native import or move the callee into the group"));
                    }
                };
                call(c->spec);
                for (auto callee : c->dispatch) call(callee);
                for (auto [_, callee] : c->fmtspecs) call(callee);
            }
            RunChildren(n, walk);
        };
        walk(sp->body);
    }
};

}  // namespace goose
