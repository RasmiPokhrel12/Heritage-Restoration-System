import { api } from '../api/client.js';
import { useAsync, useTitle } from '../hooks/useAsync.js';

const MODULES = [
  ['Preprocessing', 'Resizes the photo, reduces noise and evens out contrast so every model sees consistent input.'],
  ['Damage detection', 'Finds cracks, missing portions and eroded surfaces and marks them on a mask.'],
  ['Restoration (LaMa)', 'Fills the masked regions by learning from the image around them, using Fourier convolutions to capture long-range structure.'],
  ['Enhancement (ESRGAN)', 'Raises resolution and brings back fine texture that restoration can leave soft.'],
  ['Recognition (CNN)', 'Classifies which monument is shown and reports how confident it is.'],
  ['Information retrieval', 'Looks up the monument in the heritage database: period, style, location and cultural significance.'],
  ['Virtual tour (Three.js)', 'Places restored images in a browser-based 3D gallery with information panels.'],
];

export default function About() {
  useTitle('How it works');
  const ai = useAsync(() => api.aiStatus(), []);
  return (
    <div className="wrap page prose">
      <h1>How it works</h1>
      <p>Every uploaded image passes through the same chain of steps. Each step is its own module, so it can be tested and improved on its own.</p>
      <dl className="modules">
        {MODULES.map(([t, d]) => (<div key={t}><dt>{t}</dt><dd>{d}</dd></div>))}
      </dl>
      {ai.data && (
        <>
          <h2>Model status</h2>
          <p>{ai.data.is_demo ? 'Some steps currently use simple stand-in algorithms while trained models are being connected.' : 'All steps are running on the trained models.'}</p>
          <ul className="chips">
            {Object.entries(ai.data.components).map(([k, v]) => <li key={k} className={v === 'real' ? 'chip chip--ok' : 'chip'}>{k.replace('_', ' ')}: {v === 'real' ? 'trained model' : 'stand-in'}</li>)}
          </ul>
        </>
      )}
      <h2>Privacy</h2>
      <p>Uploaded images are stored under random file names. A restored image only appears in a public tour if you tick the box on the restore page.</p>
    </div>
  );
}
