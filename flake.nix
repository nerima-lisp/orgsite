{
  description = "Org-based static site generator";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    cl-nix-forge.url = "github:nerima-lisp/cl-nix-forge/26c39c93aed5bc2445d131a491c381413174650c";
    cl-nix-forge.inputs.nixpkgs.follows = "nixpkgs";
    cl-org-kit.url = "github:nerima-lisp/cl-org-kit/ec1a78745d2f9592716fc589400e159d16a3d9a6";
    cl-org-kit.inputs.nixpkgs.follows = "nixpkgs";
    cl-org-kit.inputs.cl-nix-forge.follows = "cl-nix-forge";
    cl-http-kit.url = "github:nerima-lisp/cl-http-kit/1d5cb0da5a4fc8086064a8752adac8d7755c4285";
    cl-http-kit.flake = false;
    cl-http-message-kit.url = "github:nerima-lisp/cl-http-message-kit/v2.0.1";
    cl-http-message-kit.flake = false;
    cl-http-message-kit.inputs.cl-weave.inputs.cl-nix-forge.follows = "cl-nix-forge";
    cl-hpack-codec-kit.url = "github:nerima-lisp/cl-hpack-codec-kit/08bc4c9ff1bcedb0624ad65d567a5e2d213b7ab9";
    cl-hpack-codec-kit.flake = false;
    cl-weave.url = "github:nerima-lisp/cl-weave/v1.7.0";
    cl-weave.inputs.nixpkgs.follows = "nixpkgs";
    cl-weave.inputs.cl-nix-forge.follows = "cl-nix-forge";
    cl-cli.url = "github:nerima-lisp/cl-cli/v1.4.1";
    cl-cli.inputs.nixpkgs.follows = "nixpkgs";
    cl-cli.inputs.cl-nix-forge.follows = "cl-nix-forge";
    cl-json-kit.url = "github:nerima-lisp/cl-json-kit/v1.3.0";
    cl-json-kit.inputs.nixpkgs.follows = "nixpkgs";
    cl-json-kit.inputs.cl-nix-forge.follows = "cl-nix-forge";
    cl-json-kit.inputs.cl-weave.inputs.cl-nix-forge.follows = "cl-nix-forge";
    treefmt-nix.url = "github:numtide/treefmt-nix";
    treefmt-nix.inputs.nixpkgs.follows = "nixpkgs";
  };

  outputs =
    {
      self,
      nixpkgs,
      cl-nix-forge,
      cl-org-kit,
      cl-weave,
      cl-http-kit,
      cl-http-message-kit,
      cl-hpack-codec-kit,
      cl-cli,
      cl-json-kit,
      treefmt-nix,
    }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-darwin"
      ];
      base = cl-nix-forge.lib.${builtins.head systems}.mkPackageFlake {
        inherit self systems nixpkgs;
        pname = "orgsite";
        asd = ./orgsite.asd;
        root = ./.;
        sourceInclude = [
          ./assets
          ./t/build/fixtures
          ./t/fixtures
        ];
        lispCheckDependencies = ctx: [ cl-weave.packages.${ctx.system}.cl-weave ];
        meta = {
          description = "Org-based static site generator";
          homepage = "https://github.com/nerima-lisp/orgsite";
          license = nixpkgs.lib.licenses.mit;
        };
        lispDependencies = ctx: [
          cl-org-kit.packages.${ctx.system}.default
          cl-cli.packages.${ctx.system}.cl-cli
          cl-json-kit.packages.${ctx.system}.default
          (ctx.cl.lispDerivation {
            pname = "cl-http-kit";
            version = ctx.cl.fromAsdSystem "${cl-http-kit}/cl-http-kit.asd";
            src = cl-http-kit;
            lispSystem = "cl-http-kit/network";
            lispDependencies = [
              (ctx.cl.lispDerivation {
                pname = "cl-http-message-kit";
                version = ctx.cl.fromAsdSystem "${cl-http-message-kit}/cl-http-message-kit.asd";
                src = cl-http-message-kit;
                lispSystem = "cl-http-message-kit";
                lispDependencies = [
                  (ctx.cl.lispDerivation {
                    pname = "cl-hpack-codec-kit";
                    version = ctx.cl.fromAsdSystem "${cl-hpack-codec-kit}/cl-hpack-codec-kit.asd";
                    src = cl-hpack-codec-kit;
                    lispSystem = "cl-hpack-codec-kit";
                  })
                ];
              })
            ];
          })
        ];
        executable = {
          programPath = "src/orgsite";
        };
        treefmt.evalModule = treefmt-nix.lib.evalModule;
      };
    in
    base
    // {
      checks = nixpkgs.lib.genAttrs systems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
        in
        base.checks.${system}
        // {
          theme =
            pkgs.runCommand "orgsite-theme-tests"
              {
                nativeBuildInputs = [
                  pkgs.sbcl
                  pkgs.python3
                  base.packages.${system}.default
                ];
              }
              ''
                cd ${./.}
                export ORGSITE_TEST_PREVIEW="$TMPDIR/orgsite-preview"
                mkdir -p "$ORGSITE_TEST_PREVIEW"
                sbcl --script t/theme/highlight.lisp
                sbcl --script t/theme/render.lisp
                python3 t/theme/check.py
                orgsite build docs "$TMPDIR/site"
                test -s "$TMPDIR/site/index.html"
                test -s "$TMPDIR/site/assets/orgsite.css"
                test -s "$TMPDIR/site/assets/orgsite.js"
                echo "1 packaged build test passed."
                touch $out
              '';
        }
      );
    };
}
