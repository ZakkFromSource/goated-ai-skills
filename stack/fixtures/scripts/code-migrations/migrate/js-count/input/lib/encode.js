function encode(text) {
  return new Buffer(text, "utf8").toString("base64");
}

const greeting = new Buffer("hello");
const scratch = new Buffer(16);
const copy = Buffer.from("already migrated");

module.exports = { encode, greeting, scratch, copy };
