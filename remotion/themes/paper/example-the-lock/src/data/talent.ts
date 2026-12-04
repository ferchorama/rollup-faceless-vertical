import {WHO} from './variant';
const TALENT = {
	andy: {name: 'ANDY', handle: '@andyyy', avatar: 'andy-avatar.png'},
	robbie: {name: 'ROBBIE', handle: '@robbieklages', avatar: 'robbie-avatar.png'},
} as const;
export const HOST = TALENT[WHO];
