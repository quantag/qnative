// Lets the tests import the world's scripts: @minecraft/server and @minecraft/server-ui become the mocks here.
import { register } from "node:module";
register("./hooks.mjs", import.meta.url);
