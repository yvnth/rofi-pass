{
  description = "a rofi frontend for pass";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs =
    { self, nixpkgs }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
      ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});

      pass = pkgs: pkgs.pass.withExtensions (exts: [ exts.pass-otp ]);

      runtimeDeps =
        pkgs: with pkgs; [
          (pass pkgs)
          rofi
          pwgen
          qrencode
          feh
          libnotify
          xdotool
          xclip
          xset
          setxkbmap
          wtype
          wl-clipboard
          coreutils
          findutils
          gawk
          gnugrep
          gnused
          util-linux
        ];

      python = pkgs: pkgs.python3.withPackages (ps: [ ps.python-gnupg ]);
    in
    {
      packages = forAllSystems (pkgs: {
        default = self.packages.${pkgs.stdenv.hostPlatform.system}.rofi-pass;

        rofi-pass = pkgs.stdenvNoCC.mkDerivation {
          pname = "rofi-pass";
          version = "1.0.0";
          src = self;

          nativeBuildInputs = [ pkgs.makeWrapper ];

          dontBuild = true;

          installPhase = ''
            runHook preInstall

            install -Dm755 rofi-pass.sh $out/bin/rofi-pass
            install -Dm755 addpass.sh $out/bin/addpass
            install -Dm644 keepass2import.py pass2csv.py -t $out/share/rofi-pass

            for prog in rofi-pass addpass; do
              wrapProgram $out/bin/$prog \
                --suffix PATH : ${pkgs.lib.makeBinPath (runtimeDeps pkgs)}
            done

            for script in keepass2import pass2csv; do
              makeWrapper ${python pkgs}/bin/python3 $out/bin/$script \
                --add-flags $out/share/rofi-pass/$script.py \
                --suffix PATH : ${
                  pkgs.lib.makeBinPath [
                    (pass pkgs)
                    pkgs.gnupg
                  ]
                }
            done

            runHook postInstall
          '';

          meta = {
            description = "a script to handle pass with rofi";
            license = pkgs.lib.licenses.gpl3Only;
            platforms = pkgs.lib.platforms.linux;
            mainProgram = "rofi-pass";
          };
        };
      });

      apps = forAllSystems (
        pkgs:
        let
          pkg = self.packages.${pkgs.stdenv.hostPlatform.system}.rofi-pass;
          app = name: {
            type = "app";
            program = "${pkg}/bin/${name}";
            meta.description = "${name} from rofi-pass";
          };
        in
        {
          default = app "rofi-pass";
          rofi-pass = app "rofi-pass";
          addpass = app "addpass";
          keepass2import = app "keepass2import";
          pass2csv = app "pass2csv";
        }
      );

      devShells = forAllSystems (pkgs: {
        default = pkgs.mkShell {
          packages = runtimeDeps pkgs ++ [
            (python pkgs)
            pkgs.gnupg
            pkgs.shellcheck
            pkgs.shfmt
          ];
        };
      });

      formatter = forAllSystems (pkgs: pkgs.nixfmt);
    };
}
