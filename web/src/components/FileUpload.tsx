import { useRef, useState, useCallback } from 'react';
import { UploadCloud, X, FileVideo } from 'lucide-react';

const ACCEPTED_TYPES = [
  'video/mp4', 'video/x-msvideo', 'video/quicktime', 'video/x-matroska',
  'video/x-flv', 'video/x-ms-wmv', 'video/webm',
  'audio/mpeg', 'audio/wav', 'audio/mp4', 'audio/aac',
  'audio/ogg', 'audio/flac',
];
const ACCEPTED_EXTS = '.mp4,.avi,.mov,.mkv,.flv,.wmv,.webm,.mp3,.wav,.m4a,.aac,.ogg,.flac';

interface FileUploadProps {
  /** 已选中的文件（受控） */
  file: File | null;
  /** 上传进度 0-100，null 表示未上传 */
  uploadProgress: number | null;
  /** 是否正在上传 */
  uploading: boolean;
  onFileSelect: (file: File) => void;
  onClear: () => void;
}

function formatSize(bytes: number): string {
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
  return `${(bytes / 1024 / 1024 / 1024).toFixed(2)} GB`;
}

export default function FileUpload({
  file,
  uploadProgress,
  uploading,
  onFileSelect,
  onClear,
}: FileUploadProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  const handleFile = useCallback(
    (f: File) => {
      if (!ACCEPTED_TYPES.includes(f.type) && !ACCEPTED_EXTS.split(',').some((ext) => f.name.toLowerCase().endsWith(ext))) {
        alert(`不支持的文件格式: ${f.name}\n支持: MP4 AVI MOV MKV MP3 WAV M4A 等`);
        return;
      }
      onFileSelect(f);
    },
    [onFileSelect],
  );

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragging(false);
      const f = e.dataTransfer.files[0];
      if (f) handleFile(f);
    },
    [handleFile],
  );

  const onInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (f) handleFile(f);
    // reset so same file can be re-selected
    e.target.value = '';
  };

  if (file) {
    return (
      <div className="border border-[var(--color-border)] rounded-lg p-3 bg-[var(--color-bg)] space-y-2">
        <div className="flex items-start gap-2">
          <FileVideo size={16} className="text-[var(--color-accent)] shrink-0 mt-0.5" />
          <div className="flex-1 min-w-0">
            <p className="text-xs font-medium text-[var(--color-text)] truncate">{file.name}</p>
            <p className="text-xs text-[var(--color-text-muted)]">{formatSize(file.size)}</p>
          </div>
          {!uploading && (
            <button onClick={onClear} className="text-[var(--color-text-muted)] hover:text-red-500 transition-colors">
              <X size={14} />
            </button>
          )}
        </div>

        {uploadProgress !== null && (
          <div className="space-y-1">
            <div className="w-full bg-[var(--color-border)] rounded-full h-1.5">
              <div
                className="bg-[var(--color-accent)] h-1.5 rounded-full transition-all"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
            <p className="text-xs text-[var(--color-text-muted)]">
              {uploadProgress < 100 ? `上传中 ${uploadProgress}%` : '上传完成，处理中...'}
            </p>
          </div>
        )}
      </div>
    );
  }

  return (
    <div
      onClick={() => inputRef.current?.click()}
      onDragEnter={(e) => { e.preventDefault(); setDragging(true); }}
      onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
      onDragLeave={() => setDragging(false)}
      onDrop={onDrop}
      className={`border-2 border-dashed rounded-lg p-5 text-center cursor-pointer transition-colors ${
        dragging
          ? 'border-[var(--color-accent)] bg-[var(--color-accent-light)]'
          : 'border-[var(--color-border)] hover:border-[var(--color-accent)] hover:bg-[var(--color-bg)]'
      }`}
    >
      <UploadCloud size={24} className="mx-auto mb-2 text-[var(--color-text-muted)]" />
      <p className="text-xs font-medium text-[var(--color-text-secondary)]">点击或拖拽视频文件到此处</p>
      <p className="text-xs text-[var(--color-text-muted)] mt-1">MP4 · AVI · MOV · MKV · MP3 · WAV · M4A 等</p>
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED_EXTS}
        onChange={onInputChange}
        className="hidden"
      />
    </div>
  );
}
