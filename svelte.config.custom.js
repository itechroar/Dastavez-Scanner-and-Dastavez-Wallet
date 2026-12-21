const id = process.env['APP_ID'];
const CARD_APP = id ? id === 'com.itechroar.dastavezwallet' : true;
module.exports = {
    replace: [[/CARD_APP/g, !!CARD_APP]]
};
