{
  description = "Org-based static site generator";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    cl-nix-forge.url = "github:nerima-lisp/cl-nix-forge/d3cbad7a28726c44436487dae154888d5931830e";
    cl-nix-forge.inputs.nixpkgs.follows = "nixpkgs";
    cl-org-kit.url = "github:nerima-lisp/cl-org-kit/ec1a78745d2f9592716fc589400e159d16a3d9a6";
    cl-org-kit.flake = false;
    cl-http-kit.url = "github:nerima-lisp/cl-http-kit/1d5cb0da5a4fc8086064a8752adac8d7755c4285";
    cl-http-kit.flake = false;
    cl-http-message-kit.url = "github:nerima-lisp/cl-http-message-kit/v2.0.1";
    cl-http-message-kit.flake = false;
    cl-hpack-codec-kit.url = "github:nerima-lisp/cl-hpack-codec-kit/08bc4c9ff1bcedb0624ad65d567a5e2d213b7ab9";
    cl-hpack-codec-kit.flake = false;
    cl-weave.url = "github:nerima-lisp/cl-weave/34cbf0290da43eae92e763e3d88786286f170283";
    cl-weave.flake = false;
    cl-cli.url = "github:nerima-lisp/cl-cli/a6737ede78916ee9a0a25c7fc220ce7ce7c7040e";
    cl-cli.flake = false;
    cl-json-kit.url = "github:nerima-lisp/cl-json-kit/e373e556bca7e99d2404217bec933d2330fb5400";
    cl-json-kit.flake = false;
    cl-host-kit = {
      url = "github:nerima-lisp/cl-host-kit/ec565470b634605e23b0d6eef0645eb15e8e3356";
      flake = false;
    };
    cl-boundary-kit = {
      url = "github:nerima-lisp/cl-boundary-kit/62e4a7df3e52061c38b7ff4f596436bdda985f71";
      flake = false;
    };
    cl-date-kit = {
      url = "github:nerima-lisp/cl-date-kit/021c00df3f4dd18cad7206221125d1596db2fae5";
      flake = false;
    };
    cl-concurrent-kit = {
      url = "github:nerima-lisp/cl-concurrent-kit/0ef20d36a0a12800f231172227bd94034611c639";
      flake = false;
    };
    cl-parser-kit = {
      url = "github:nerima-lisp/cl-parser-kit/6379014e6d85bdaecc57157611baa4ddf4b2b206";
      flake = false;
    };
    cl-regex-kit = {
      url = "github:nerima-lisp/cl-regex-kit/0e5eef4a89a597235ae4c9e80f016bb24c655c83";
      flake = false;
    };
    cl-codec-kit = {
      url = "github:nerima-lisp/cl-codec-kit/5885db990560b1aa3992a88daceea010b9adc1d2";
      flake = false;
    };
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
      cl-host-kit,
      cl-boundary-kit,
      cl-date-kit,
      cl-concurrent-kit,
      cl-parser-kit,
      cl-regex-kit,
      cl-codec-kit,
      treefmt-nix,
    }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-darwin"
      ];
      kit =
        ctx: name: src: deps:
        ctx.cl.lispDerivation {
          pname = name;
          version = ctx.cl.fromAsdSystem "${src}/${name}.asd";
          inherit src;
          lispSystem = name;
          lispDependencies = deps;
          doCheck = false;
        };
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
        lispCheckDependencies = ctx: [ (kit ctx "cl-weave" cl-weave [ ]) ];
        meta = {
          description = "Org-based static site generator";
          homepage = "https://github.com/nerima-lisp/orgsite";
          license = nixpkgs.lib.licenses.mit;
        };
        lispDependencies =
          ctx:
          let
            host = kit ctx "cl-host-kit" cl-host-kit [ ];
            boundary = kit ctx "cl-boundary-kit" cl-boundary-kit [ host ];
            date = kit ctx "cl-date-kit" cl-date-kit [ ];
            concurrent = kit ctx "cl-concurrent-kit" cl-concurrent-kit [
              boundary
              date
            ];
            parser = kit ctx "cl-parser-kit" cl-parser-kit [ ];
            regex = kit ctx "cl-regex-kit" cl-regex-kit [
              concurrent
              parser
            ];
            codec = kit ctx "cl-codec-kit" cl-codec-kit [ ];
          in
          [
            (ctx.cl.lispDerivation {
              pname = "cl-org-kit";
              version = ctx.cl.fromAsdSystem "${cl-org-kit}/cl-org-kit.asd";
              src = cl-org-kit;
              lispSystem = "cl-org-kit";
              lispDependencies = [
                parser
                regex
                codec
                date
              ];
              doCheck = false;
              nativeBuildInputs = [
                ctx.pkgs.perl
                ctx.pkgs.tzdata
              ];
              TZDIR = "${ctx.pkgs.tzdata}/share/zoneinfo";
            })
            (kit ctx "cl-cli" cl-cli [ host ])
            (kit ctx "cl-json-kit" cl-json-kit [ ])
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
      packages = nixpkgs.lib.genAttrs systems (
        system:
        base.packages.${system}
        // {
          docs = cl-nix-forge.lib.${system}.mkOrgsiteDocs {
            root = ./docs;
            orgsite = base.packages.${system}.default;
            pname = "orgsite-docs";
          };
        }
      );
      checks = nixpkgs.lib.genAttrs systems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
        in
        base.checks.${system}
        // {
          docs = self.packages.${system}.docs;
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
