const path = require("path");
const { getDefaultConfig } = require("expo/metro-config");

const projectRoot = __dirname;
const monorepoRoot = path.resolve(projectRoot, "../..");

const config = getDefaultConfig(projectRoot);
config.watchFolders = [path.resolve(monorepoRoot, "packages/shared-types")];
config.resolver.extraNodeModules = {
  "@smartstudy/shared-types": path.resolve(monorepoRoot, "packages/shared-types"),
};

module.exports = config;
