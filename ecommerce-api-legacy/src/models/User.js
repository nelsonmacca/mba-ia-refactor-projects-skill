const bcrypt = require('bcryptjs');

const HASH_ROUNDS = 12;

function hashPassword(plaintext) {
    return bcrypt.hashSync(plaintext, HASH_ROUNDS);
}

function checkPassword(plaintext, hash) {
    return bcrypt.compareSync(plaintext, hash);
}

function toPublicDict(user) {
    return { id: user.id, name: user.name, email: user.email };
}

module.exports = { hashPassword, checkPassword, toPublicDict };
