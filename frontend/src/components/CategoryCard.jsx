import React from 'react';

export default function CategoryCard({ category, title, description, icon, isSelected, onSelect }) {
  return (
    <button
      onClick={() => onSelect?.(category)}
      className={`card-civic flex items-center gap-4 w-full text-left transition-all duration-200 ${
        isSelected
          ? 'ring-4 ring-navy-400 bg-navy-50 border-navy-300 scale-[1.02]'
          : 'hover:scale-[1.01]'
      }`}
      aria-pressed={isSelected}
      aria-label={`${title}: ${description}`}
    >
      <span className="text-4xl sm:text-5xl flex-shrink-0">{icon}</span>
      <div className="flex-1 min-w-0">
        <h3 className="text-lg sm:text-xl font-bold text-gray-800">{title}</h3>
        <p className="text-sm sm:text-base text-gray-500 mt-1 leading-snug">{description}</p>
      </div>
      {isSelected && (
        <span className="text-3xl text-navy-600 flex-shrink-0">✅</span>
      )}
    </button>
  );
}

