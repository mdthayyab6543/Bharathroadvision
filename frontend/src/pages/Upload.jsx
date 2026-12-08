// frontend/src/pages/Upload.jsx
import { useEffect, useRef, useState } from 'react';
import { 
  RiUploadCloud2Line, 
  RiScan2Line, 
  RiMapPinLine, 
  RiCheckLine, 
  RiCloseLine,
  RiAlertLine,
  RiImageLine,
  RiCompass3Line,
  RiMicLine,
  RiMicOffLine
} from 'react-icons/ri';
import { uploadImage, uploadBatchImages, uploadVideo, fetchGeoJSON, formatApiError } from '../api/client';
import Disclaimer from '../components/Disclaimer';
import SeverityBadge from '../components/SeverityBadge';

export default function Upload() {
  const [file, setFile] = useState(null);
  const [batchMode, setBatchMode] = useState(false);
  const [videoMode, setVideoMode] = useState(false);
  const [cameraMode, setCameraMode] = useState(false);
  const [autoDetectCam, setAutoDetectCam] = useState(false);
  const [privacyBlur, setPrivacyBlur] = useState(false);
  const [offlineQueue, setOfflineQueue] = useState(() => {
    try { return JSON.parse(localStorage.getItem('brv_offline_queue') || '[]'); } catch { return []; }
  });
  const videoCamRef = useRef(null);
  const streamRef = useRef(null);
  const [batchFiles, setBatchFiles] = useState([]);
  const [batchResults, setBatchResults] = useState(null);
  const [preview, setPreview] = useState(null);
  const [latitude, setLatitude] = useState('');
  const [longitude, setLongitude] = useState('');
  const [showGpsInputs, setShowGpsInputs] = useState(false);
  const [geoLocating, setGeoLocating] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [fieldNotes, setFieldNotes] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [existingPoints, setExistingPoints] = useState([]);
  const [nearbyWarning, setNearbyWarning] = useState(null);
  const [resolvedAddress, setResolvedAddress] = useState('');
  const recognitionRef = useRef(null);
  const fileRef = useRef(null);

  useEffect(() => {
    if (!cameraMode || !autoDetectCam) return;
    const id = setInterval(() => {
      const v = videoCamRef.current;
      if (!v || loading) return;
      const canvas = document.createElement('canvas');
      canvas.width = v.videoWidth || 640;
      canvas.height = v.videoHeight || 480;
      canvas.getContext('2d').drawImage(v, 0, 0);
      canvas.toBlob(async (blob) => {
        if (!blob) return;
        const fd = new FormData();
        fd.append('file', new File([blob], `auto_${Date.now()}.jpg`, { type: 'image/jpeg' }));
        if (privacyBlur) fd.append('privacy_blur', 'true');
        if (latitude && longitude) {
          fd.append('latitude', latitude);
          fd.append('longitude', longitude);
        }
        try {
          const resp = await uploadImage(fd);
          setResult(resp.data);
        } catch {}
      }, 'image/jpeg', 0.85);
    }, 2000);
    return () => clearInterval(id);
  }, [cameraMode, autoDetectCam, loading, privacyBlur, latitude, longitude]);

  useEffect(() => {
    fetchGeoJSON()
      .then((res) => setExistingPoints(res.data?.features || []))
      .catch(() => {});
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          setLatitude((prev) => prev || pos.coords.latitude.toFixed(6));
          setLongitude((prev) => prev || pos.coords.longitude.toFixed(6));
        },
        () => {},
        { timeout: 8000 }
      );
    }
  }, []);

  useEffect(() => {
    if (!cameraMode || !autoDetectCam) return;
    const id = setInterval(() => {
      const v = videoCamRef.current;
      if (!v || loading) return;
      const canvas = document.createElement('canvas');
      canvas.width = v.videoWidth || 640;
      canvas.height = v.videoHeight || 480;
      canvas.getContext('2d').drawImage(v, 0, 0);
      canvas.toBlob(async (blob) => {
        if (!blob) return;
        const fd = new FormData();
        fd.append('file', new File([blob], `auto_${Date.now()}.jpg`, { type: 'image/jpeg' }));
        if (privacyBlur) fd.append('privacy_blur', 'true');
        if (latitude && longitude) {
          fd.append('latitude', latitude);
          fd.append('longitude', longitude);
        }
        try {
          const resp = await uploadImage(fd);
          setResult(resp.data);
        } catch {}
      }, 'image/jpeg', 0.85);
    }, 2000);
    return () => clearInterval(id);
  }, [cameraMode, autoDetectCam, loading, privacyBlur, latitude, longitude]);

  useEffect(() => {
    const lat = parseFloat(latitude);
    const lon = parseFloat(longitude);
    if (Number.isNaN(lat) || Number.isNaN(lon) || existingPoints.length === 0) {
      setNearbyWarning(null);
      return;
    }
    const toRad = (v) => (v * Math.PI) / 180;
    const haversineMeters = (lat1, lon1, lat2, lon2) => {
      const R = 6371000;
      const dLat = toRad(lat2 - lat1);
      const dLon = toRad(lon2 - lon1);
      const a =
        Math.sin(dLat / 2) ** 2 +
        Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
      return 2 * R * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    };

    const match = existingPoints.find((f) => {
      const coords = f.geometry?.coordinates;
      if (!coords || coords.length < 2) return false;
      return haversineMeters(lat, lon, coords[1], coords[0]) <= 15;
    });

    if (match) {
      const recId = match.properties?.id || match.properties?.record_id || 'existing';
      setNearbyWarning(`Duplicate Hazard Notice: Record #${recId} is already reported within 15m of these coordinates.`);
    } else {
      setNearbyWarning(null);
    }
  }, [latitude, longitude, existingPoints]);

  useEffect(() => {
    if (!cameraMode || !autoDetectCam) return;
    const id = setInterval(() => {
      const v = videoCamRef.current;
      if (!v || loading) return;
      const canvas = document.createElement('canvas');
      canvas.width = v.videoWidth || 640;
      canvas.height = v.videoHeight || 480;
      canvas.getContext('2d').drawImage(v, 0, 0);
      canvas.toBlob(async (blob) => {
        if (!blob) return;
        const fd = new FormData();
        fd.append('file', new File([blob], `auto_${Date.now()}.jpg`, { type: 'image/jpeg' }));
        if (privacyBlur) fd.append('privacy_blur', 'true');
        if (latitude && longitude) {
          fd.append('latitude', latitude);
          fd.append('longitude', longitude);
        }
        try {
          const resp = await uploadImage(fd);
          setResult(resp.data);
        } catch {}
      }, 'image/jpeg', 0.85);
    }, 2000);
    return () => clearInterval(id);
  }, [cameraMode, autoDetectCam, loading, privacyBlur, latitude, longitude]);

  useEffect(() => {
    const lat = parseFloat(latitude);
    const lon = parseFloat(longitude);
    if (Number.isNaN(lat) || Number.isNaN(lon)) {
      setResolvedAddress('');
      return;
    }
    const timer = setTimeout(() => {
      fetch(`https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${lat}&lon=${lon}`)
        .then((r) => (r.ok ? r.json() : null))
        .then((data) => setResolvedAddress(data?.display_name || ''))
        .catch(() => setResolvedAddress(''));
    }, 500);
    return () => clearTimeout(timer);
  }, [latitude, longitude]);

  function processSelectedFile(f) {
    if (!f) return;
    if (!f.type.startsWith('image/')) {
      setError('Please upload a valid JPEG or PNG road inspection image.');
      return;
    }
    setFile(f);
    setResult(null);
    setError(null);
    const reader = new FileReader();
    reader.onloadend = () => setPreview(reader.result);
    reader.readAsDataURL(f);
  }

  function handleFileChange(e) {
    if (batchMode) {
      const selected = Array.from(e.target.files || []);
      if (selected.length === 0) return;
      setBatchFiles(selected);
      setBatchResults(null);
      setError(null);
      return;
    }
    processSelectedFile(e.target.files[0]);
  }

  function handleDrop(e) {
    e.preventDefault();
    setDragOver(false);
    if (batchMode && e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      setBatchFiles(Array.from(e.dataTransfer.files));
      setBatchResults(null);
      setError(null);
      return;
    }
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      processSelectedFile(e.dataTransfer.files[0]);
    }
  }

  function handleGetLocation() {
    if (!navigator.geolocation) {
      alert('Geolocation is not supported by your browser.');
      return;
    }
    setGeoLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLatitude(pos.coords.latitude.toFixed(6));
        setLongitude(pos.coords.longitude.toFixed(6));
        setShowGpsInputs(true);
        setGeoLocating(false);
      },
      (err) => {
        alert(`Location access denied or unavailable: ${err.message}`);
        setGeoLocating(false);
      },
      { timeout: 10000 }
    );
  }

  async function handleUpload() {
    if (videoMode) {
      if (!file) return;
      setLoading(true);
      setError(null);
      setBatchResults(null);
      const fd = new FormData();
      fd.append('file', file);
      if (latitude && longitude) {
        fd.append('latitude', latitude);
        fd.append('longitude', longitude);
      }
      try {
        const resp = await uploadVideo(fd);
        setBatchResults(resp.data || []);
      } catch (e) {
        setError(formatApiError(e));
      } finally {
        setLoading(false);
      }
      return;
    }

    if (batchMode) {
      if (batchFiles.length === 0) return;
      setLoading(true);
      setError(null);
      setBatchResults(null);
      const fd = new FormData();
      batchFiles.forEach((f) => fd.append('files', f));
      if (latitude && longitude) {
        fd.append('latitude', latitude);
        fd.append('longitude', longitude);
      }
      try {
        const resp = await uploadBatchImages(fd);
        setBatchResults(resp.data || []);
      } catch (e) {
        setError(formatApiError(e));
      } finally {
        setLoading(false);
      }
      return;
    }

    if (!file) return;
    setLoading(true);
    setError(null);
    setResult(null);

    const fd = new FormData();
    fd.append('file', file);
    if (privacyBlur) fd.append('privacy_blur', 'true');
    if (latitude && longitude) {
      fd.append('latitude', latitude);
      fd.append('longitude', longitude);
    }

    try {
      const resp = await uploadImage(fd);
      setResult(resp.data);
    } catch (e) {
      setError(formatApiError(e));
    } finally {
      setLoading(false);
    }
  }

  function handleReset() {
    setFile(null);
    setPreview(null);
    setResult(null);
    setError(null);
    setLatitude('');
    setLongitude('');
    setFieldNotes('');
    if (isListening && recognitionRef.current) {
      recognitionRef.current.stop();
      setIsListening(false);
    }
    if (fileRef.current) fileRef.current.value = '';
  }

  function toggleVoiceDictation() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert('Voice dictation is not supported in this browser. Please use Chrome or Edge, or type your field notes manually.');
      return;
    }

    if (isListening && recognitionRef.current) {
      recognitionRef.current.stop();
      setIsListening(false);
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = 'en-IN';
    recognition.interimResults = true;
    recognition.continuous = true;

    recognition.onresult = (event) => {
      let transcript = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        if (event.results[i].isFinal) {
          transcript += event.results[i][0].transcript + ' ';
        }
      }
      if (transcript.trim()) {
        setFieldNotes((prev) => (prev ? `${prev.trim()} ${transcript.trim()}` : transcript.trim()));
      }
    };

    recognition.onerror = () => {
      setIsListening(false);
    };

    recognition.onend = () => {
      setIsListening(false);
    };

    recognitionRef.current = recognition;
    recognition.start();
    setIsListening(true);
  }

  return (
    <div className="page-container brv-fade-in">
      <div className="page-header">
        <h1 className="page-title">
          <RiScan2Line /> AI Road Damage Inference & Geotagging
        </h1>
        <p className="page-subtitle">
          Submit high-resolution road surface imagery for automated YOLO11n defect detection, bounding-box localizations, and heuristic severity assessment.
        </p>
      </div>

      <Disclaimer text="Detections are inferred using a fine-tuned YOLO11n neural network. Bounding-box area indicates visual hazard prominence and does not measure physical cavity depth or asphalt thickness." />

      <div style={{ display: 'grid', gridTemplateColumns: preview ? '1.1fr 0.9fr' : '1fr', gap: '2rem', alignItems: 'start' }}>
        {/* Upload Form Box */}
        <div className="brv-card">
          <h2 style={{ fontSize: '1.15rem', color: 'var(--brv-navy)', margin: '0 0 1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <RiUploadCloud2Line /> Road Inspection Imagery Submission
          </h2>

          {/* Drag & Drop Zone */}
          <div
            onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
            onDragLeave={() => setDragOver(false)}
            onDrop={handleDrop}
            onClick={() => fileRef.current?.click()}
            style={{
              border: `2px dashed ${dragOver ? 'var(--brv-saffron)' : 'var(--brv-border-dark)'}`,
              borderRadius: 'var(--radius-md)',
              padding: '2.5rem 1.5rem',
              textAlign: 'center',
              cursor: 'pointer',
              background: dragOver ? '#fff8eb' : 'var(--brv-bg)',
              transition: 'var(--transition)',
              marginBottom: '1.25rem'
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.5rem', marginBottom: '0.6rem' }}>
              <button
                type="button"
                className={`btn ${batchMode ? 'btn-saffron' : 'btn-outline'}`}
                style={{ padding: '0.3rem 0.75rem', fontSize: '0.8rem' }}
                onClick={() => {
                  setBatchMode((prev) => !prev);
                  setVideoMode(false);
                  setFile(null);
                  setPreview(null);
                  setBatchFiles([]);
                  setBatchResults(null);
                  setResult(null);
                }}
              >
                {batchMode ? 'Single Image Mode' : 'Batch Multi-Image'}
              </button>
              <button
                type="button"
                className={`btn ${videoMode ? 'btn-saffron' : 'btn-outline'}`}
                style={{ padding: '0.3rem 0.75rem', fontSize: '0.8rem' }}
                onClick={() => {
                  setVideoMode((prev) => !prev);
                  setBatchMode(false);
                  setCameraMode(false);
                  setFile(null);
                  setPreview(null);
                  setBatchFiles([]);
                  setBatchResults(null);
                  setResult(null);
                }}
              >
                {videoMode ? 'Single Image Mode' : 'Dashcam Video'}
              </button>
              <button
                type="button"
                className={`btn ${cameraMode ? 'btn-saffron' : 'btn-outline'}`}
                style={{ padding: '0.3rem 0.75rem', fontSize: '0.8rem' }}
                onClick={async (e) => {
                  e.stopPropagation();
                  if (cameraMode) {
                    streamRef.current?.getTracks().forEach((t) => t.stop());
                    setCameraMode(false);
                  } else {
                    try {
                      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
                      streamRef.current = stream;
                      setCameraMode(true);
                      setTimeout(() => {
                        if (videoCamRef.current) videoCamRef.current.srcObject = stream;
                      }, 100);
                    } catch {
                      setError('Camera access denied or unavailable.');
                    }
                  }
                }}
              >
                {cameraMode ? 'Close Camera' : '📷 Live Camera'}
              </button>
            </div>
            {cameraMode && (
              <div style={{ marginBottom: '0.75rem' }} onClick={(e) => e.stopPropagation()}>
                <video ref={videoCamRef} autoPlay playsInline muted style={{ width: '100%', maxHeight: '240px', borderRadius: '6px', background: '#000' }} />
                <label style={{ display: 'inline-flex', alignItems: 'center', gap: '0.4rem', marginTop: '0.45rem', fontSize: '0.8rem', fontWeight: 600, color: 'var(--brv-navy)' }}>
                  <input type="checkbox" checked={autoDetectCam} onChange={(e) => setAutoDetectCam(e.target.checked)} />
                  Auto-Detect every 2s
                </label>
                <button
                  type="button"
                  className="btn btn-primary"
                  style={{ marginTop: '0.5rem', width: '100%' }}
                  onClick={() => {
                    const v = videoCamRef.current;
                    if (!v) return;
                    const canvas = document.createElement('canvas');
                    canvas.width = v.videoWidth || 640;
                    canvas.height = v.videoHeight || 480;
                    canvas.getContext('2d').drawImage(v, 0, 0);
                    canvas.toBlob((blob) => {
                      if (!blob) return;
                      const camFile = new File([blob], `cam_${Date.now()}.jpg`, { type: 'image/jpeg' });
                      processSelectedFile(camFile);
                    }, 'image/jpeg', 0.9);
                  }}
                >
                  Capture Frame for Detection
                </button>
              </div>
            )}
            <input 
              type="file" 
              ref={fileRef} 
              onChange={handleFileChange} 
              accept={videoMode ? 'video/mp4,video/avi,video/quicktime,.mp4,.avi,.mov,.mkv' : 'image/jpeg,image/png'} 
              multiple={batchMode}
              style={{ display: 'none' }} 
            />
            <RiUploadCloud2Line style={{ fontSize: '3rem', color: dragOver ? 'var(--brv-saffron)' : 'var(--brv-text-muted)', marginBottom: '0.5rem' }} />
            <div style={{ fontWeight: 700, color: 'var(--brv-navy)', fontSize: '1rem', marginBottom: '0.25rem' }}>
              {batchMode
                ? (batchFiles.length > 0 ? `${batchFiles.length} images selected for batch inference` : 'Choose multiple images for batch inspection')
                : (file ? file.name : 'Choose an image or drag & drop here')}
            </div>
            <div style={{ fontSize: '0.8rem', color: 'var(--brv-text-muted)' }}>
              Supports high-resolution JPEG, JPG, PNG (Max 15MB)
            </div>
          </div>

          {/* Optional GPS Tagging Bar */}
          <div style={{ background: '#f8fafc', border: '1px solid var(--brv-border)', borderRadius: 'var(--radius-sm)', padding: '1rem', marginBottom: '1.25rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.875rem', fontWeight: 600, color: 'var(--brv-navy)' }}>
                <RiCompass3Line /> Spatial Geotagging
              </div>
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <button 
                  type="button" 
                  className="btn btn-outline" 
                  style={{ padding: '0.3rem 0.65rem', fontSize: '0.75rem' }}
                  onClick={handleGetLocation}
                  disabled={geoLocating}
                >
                  <RiMapPinLine /> {geoLocating ? 'Locating…' : 'Detect Browser GPS'}
                </button>
                <button 
                  type="button" 
                  className="btn btn-outline" 
                  style={{ padding: '0.3rem 0.65rem', fontSize: '0.75rem' }}
                  onClick={() => setShowGpsInputs(!showGpsInputs)}
                >
                  {showGpsInputs ? 'Hide Coordinates' : 'Manual GPS'}
                </button>
              </div>
            </div>

            {(showGpsInputs || latitude || longitude) && (
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem', marginTop: '0.75rem' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: 'var(--brv-text-secondary)', marginBottom: '0.25rem' }}>
                    Latitude (°N)
                  </label>
                  <input
                    type="number"
                    step="any"
                    value={latitude}
                    onChange={(e) => setLatitude(e.target.value)}
                    placeholder="e.g. 12.971600"
                    style={{ width: '100%', padding: '0.45rem', fontSize: '0.85rem', border: '1px solid var(--brv-border-dark)', borderRadius: '4px' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: 'var(--brv-text-secondary)', marginBottom: '0.25rem' }}>
                    Longitude (°E)
                  </label>
                  <input
                    type="number"
                    step="any"
                    value={longitude}
                    onChange={(e) => setLongitude(e.target.value)}
                    placeholder="e.g. 77.594600"
                    style={{ width: '100%', padding: '0.45rem', fontSize: '0.85rem', border: '1px solid var(--brv-border-dark)', borderRadius: '4px' }}
                  />
                </div>
              </div>
            )}
            {nearbyWarning && (
              <div style={{ marginTop: '0.75rem', padding: '0.6rem 0.75rem', background: '#fef3c7', border: '1px solid #f59e0b', borderRadius: '6px', color: '#92400e', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
                <RiAlertLine style={{ flexShrink: 0 }} /> <span>{nearbyWarning}</span>
              </div>
            )}
            {resolvedAddress && (
              <div style={{ marginTop: '0.5rem', fontSize: '0.8rem', color: 'var(--brv-text-secondary)' }}>
                📍 <strong>Resolved Location:</strong> {resolvedAddress}
              </div>
            )}
          </div>

          {/* Voice-to-Report Field Notes */}
          <div style={{ background: '#f8fafc', border: '1px solid var(--brv-border)', borderRadius: 'var(--radius-sm)', padding: '1rem', marginBottom: '1.25rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.6rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.875rem', fontWeight: 600, color: 'var(--brv-navy)' }}>
                <RiMicLine /> Field Inspector Voice Notes (Optional)
              </div>
              <button
                type="button"
                className={`btn ${isListening ? 'btn-saffron' : 'btn-outline'}`}
                style={{ padding: '0.3rem 0.75rem', fontSize: '0.75rem' }}
                onClick={toggleVoiceDictation}
              >
                {isListening ? <><RiMicOffLine /> Stop Listening…</> : <><RiMicLine /> Dictate Note</>}
              </button>
            </div>
            <textarea
              rows={2}
              value={fieldNotes}
              onChange={(e) => setFieldNotes(e.target.value)}
              placeholder="Speak or type road condition notes (e.g., 'Deep waterlogged pothole near junction, heavy two-wheeler traffic')..."
              style={{ width: '100%', padding: '0.55rem', fontSize: '0.825rem', border: '1px solid var(--brv-border-dark)', borderRadius: '4px', resize: 'vertical', fontFamily: 'inherit' }}
            />
          </div>

          {error && (
            <div className="state-box state-error" style={{ marginBottom: '1rem' }}>
              <strong>Inference Pipeline Error:</strong>
              <div style={{ marginTop: '0.25rem' }}>{error}</div>
            </div>
          )}

          {/* Privacy Blur & Offline Queue Controls */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '1rem', fontSize: '0.82rem' }}>
            <label style={{ display: 'inline-flex', alignItems: 'center', gap: '0.4rem', cursor: 'pointer', fontWeight: 600, color: 'var(--brv-navy)' }}>
              <input type="checkbox" checked={privacyBlur} onChange={(e) => setPrivacyBlur(e.target.checked)} />
              Privacy Blur (Auto-blur upper horizon/faces/plates)
            </label>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              {file && preview && (
                <button
                  type="button"
                  className="btn btn-outline"
                  style={{ padding: '0.25rem 0.6rem', fontSize: '0.78rem' }}
                  onClick={() => {
                    const next = [...offlineQueue, { name: file.name, dataUrl: preview, latitude, longitude }];
                    setOfflineQueue(next);
                    localStorage.setItem('brv_offline_queue', JSON.stringify(next));
                  }}
                >
                  Save Offline
                </button>
              )}
              {offlineQueue.length > 0 && (
                <button
                  type="button"
                  className="btn btn-saffron"
                  style={{ padding: '0.25rem 0.6rem', fontSize: '0.78rem' }}
                  onClick={async () => {
                    setLoading(true);
                    try {
                      for (const item of offlineQueue) {
                        const res = await fetch(item.dataUrl);
                        const blob = await res.blob();
                        const fd = new FormData();
                        fd.append('file', new File([blob], item.name, { type: 'image/jpeg' }));
                        if (item.latitude && item.longitude) {
                          fd.append('latitude', item.latitude);
                          fd.append('longitude', item.longitude);
                        }
                        await uploadImage(fd);
                      }
                      setOfflineQueue([]);
                      localStorage.removeItem('brv_offline_queue');
                    } catch (e) {
                      setError(formatApiError(e));
                    } finally {
                      setLoading(false);
                    }
                  }}
                >
                  Sync Offline Queue ({offlineQueue.length})
                </button>
              )}
            </div>
          </div>

          <div style={{ display: 'flex', gap: '0.75rem' }}>
            <button
              className="btn btn-saffron"
              onClick={handleUpload}
              disabled={!file || loading}
              style={{ flex: 1, padding: '0.75rem' }}
            >
              <RiScan2Line /> {loading ? 'Executing Neural Inference…' : 'Run YOLO11n Detection'}
            </button>
            {file && (
              <button className="btn btn-outline" onClick={handleReset} disabled={loading}>
                Reset
              </button>
            )}
          </div>
        </div>

        {/* Live Preview & Result Inspector */}
        {preview && (
          <div className="brv-card">
            <h2 style={{ fontSize: '1.15rem', color: 'var(--brv-navy)', margin: '0 0 1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <RiImageLine /> Visual Analysis Workspace
            </h2>

            <div style={{ position: 'relative', background: '#0b2545', borderRadius: 'var(--radius-sm)', overflow: 'hidden', textAlign: 'center', marginBottom: '1rem' }}>
              <div style={{ position: 'relative', display: 'inline-block', maxWidth: '100%' }}>
                <img 
                  src={preview} 
                  alt="Upload preview" 
                  style={{ maxWidth: '100%', maxHeight: '380px', objectFit: 'contain', display: 'block', margin: '0 auto' }} 
                />
                {result?.detections?.length > 0 && result.image_width > 0 && result.image_height > 0 && result.detections.map((det, idx) => {
                  const [x1, y1, x2, y2] = det.bbox_xyxy;
                  const left = (x1 / result.image_width) * 100;
                  const top = (y1 / result.image_height) * 100;
                  const width = ((x2 - x1) / result.image_width) * 100;
                  const height = ((y2 - y1) / result.image_height) * 100;
                  const sev = (det.severity_category || 'LOW').toUpperCase();
                  const color = sev === 'HIGH' ? '#ef4444' : sev === 'MEDIUM' ? '#f59e0b' : '#22c55e';
                  return (
                    <div
                      key={idx}
                      style={{
                        position: 'absolute',
                        left: `${left}%`,
                        top: `${top}%`,
                        width: `${width}%`,
                        height: `${height}%`,
                        border: `2.5px solid ${color}`,
                        boxShadow: '0 0 0 1px rgba(0,0,0,0.45)',
                        pointerEvents: 'none',
                        borderRadius: '2px',
                      }}
                    >
                      <span
                        style={{
                          position: 'absolute',
                          top: '-18px',
                          left: '-2px',
                          background: color,
                          color: '#fff',
                          fontSize: '0.65rem',
                          fontWeight: 700,
                          padding: '1px 5px',
                          borderRadius: '3px',
                          whiteSpace: 'nowrap',
                        }}
                      >
                        #{idx + 1} · {Math.round(det.confidence * 100)}% · {sev}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Inference Results Render */}
            {batchResults && (
              <div className="brv-card brv-fade-in" style={{ marginTop: '1.5rem' }}>
                <h3 style={{ margin: '0 0 0.75rem', color: 'var(--brv-navy)' }}>
                  Batch Inspection Complete ({batchResults.length} images processed)
                </h3>
                <div style={{ overflowX: 'auto' }}>
                  <table className="brv-table">
                    <thead>
                      <tr>
                        <th>Filename</th>
                        <th>Detections</th>
                        <th>Status</th>
                        <th>GPS</th>
                      </tr>
                    </thead>
                    <tbody>
                      {batchResults.map((item, idx) => (
                        <tr key={idx}>
                          <td>{item.original_filename}</td>
                          <td><strong>{item.detection_count}</strong></td>
                          <td>{item.detection_status}</td>
                          <td>{item.gps_status}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {result && (
              <div className="brv-fade-in" style={{ borderTop: '2px solid var(--brv-border)', paddingTop: '1rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
                  <h3 style={{ margin: 0, fontSize: '1rem', color: 'var(--brv-navy)' }}>
                    Inference Verdict ({result.detections?.length || 0} defects found)
                  </h3>
                  <span className={`badge ${result.gps?.status === 'VALID' ? 'badge-low' : 'badge-neutral'}`}>
                    GPS: {result.gps?.status || 'MISSING'}
                  </span>
                </div>

                {result.detections?.length > 0 ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                    {result.detections.map((d, idx) => (
                      <div 
                        key={idx}
                        style={{
                          background: '#f8fafc',
                          border: '1px solid var(--brv-border)',
                          borderRadius: 'var(--radius-sm)',
                          padding: '0.65rem 0.85rem',
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          fontSize: '0.85rem'
                        }}
                      >
                        <div>
                          <strong>Defect #{idx + 1}</strong>
                          <span style={{ color: 'var(--brv-text-muted)', marginLeft: '0.5rem' }}>
                            Confidence: {(d.confidence * 100).toFixed(1)}%
                          </span>
                        </div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                          <SeverityBadge category={d.severity_category} score={d.severity_score} />
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div style={{ background: '#f0fdf4', color: '#166534', padding: '0.75rem', borderRadius: 'var(--radius-sm)', fontSize: '0.875rem' }}>
                    ✓ No pavement hazards detected by the model above threshold. Surface clean.
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
