// Сторінки послуг v2: велика сцена біля заголовка або сцени в картках списку послуг.
import {near} from './common.js';
near(document.querySelector('.s3.big') || document.querySelector('.grid.svc'), () => import('./services.js').then(x => x.mountServices));
