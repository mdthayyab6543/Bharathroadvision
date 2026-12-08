// frontend/src/components/Disclaimer.jsx
import { RiAlertLine } from 'react-icons/ri';

export default function Disclaimer({ text = null }) {
  return (
    <div className="disclaimer-box">
      <RiAlertLine className="disclaimer-icon" />
      <div>
        <strong>Academic Research Prototype:</strong>{' '}
        {text ||
          'Visual severity scores are heuristic estimations based on bounding box proportions. This platform does not provide engineering-grade pavement structural depth or official certification.'}
      </div>
    </div>
  );
}
