import { DocumentInfo, downloadDocument } from "../api";
import { bookThemeClass } from "./bookTheme";
import "./BookLibrary.css";

type Props = {
  documents: DocumentInfo[];
};

export default function BookLibrary({ documents }: Props) {
  if (!documents.length) return null;

  return (
    <aside className="book-library">
      <div className="library-header">
        <h2>Curriculum books</h2>
        <p className="library-sub">Download official DSHS PDFs for offline study</p>
      </div>
      <ul className="library-list">
        {documents.map((doc) => {
          const theme = bookThemeClass(doc.source_type);
          return (
            <li key={doc.id} className={`library-item ${theme}`}>
              <span className="library-accent" aria-hidden />
              <div className="library-info">
                <span className="library-track">{doc.source_type_label}</span>
                <span className="library-title">{doc.title}</span>
                <span className="library-meta">
                  {doc.page_count} pages
                  {doc.file_size_label && <> · {doc.file_size_label}</>}
                </span>
              </div>
              {doc.downloadable !== false ? (
                <button
                  type="button"
                  className="download-btn"
                  onClick={() =>
                    downloadDocument(doc.id, doc.filename).catch(() => {
                      alert("Download failed. Please try again.");
                    })
                  }
                  title={`Download ${doc.filename}`}
                >
                  ↓ PDF
                </button>
              ) : (
                <span className="unavailable">Unavailable</span>
              )}
            </li>
          );
        })}
      </ul>
    </aside>
  );
}
