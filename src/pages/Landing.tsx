import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Loader2 } from 'lucide-react';
import { cn } from '@/lib/utils';

const Landing = () => {
  const [animationComplete, setAnimationComplete] = useState(false);
  const [showLoader, setShowLoader] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    // Initialize theme from localStorage or system preference
    const savedTheme = localStorage.getItem('theme');
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    const shouldBeDark = savedTheme === 'dark' || (!savedTheme && prefersDark);
    document.documentElement.classList.toggle('dark', shouldBeDark);

    // Mark animation as complete after all letters finish (last letter: 0.1 + 4*0.12 + 0.8 = ~1.4s, add buffer)
    const animationTimer = setTimeout(() => {
      setAnimationComplete(true);
      setShowLoader(true);
    }, 1600);

    // Auto-redirect after animation + loader (2 seconds total)
    const redirectTimer = setTimeout(() => {
      navigate('/app');
    }, 2500); // 1.6s animation + ~0.4s loader

    return () => {
      clearTimeout(animationTimer);
      clearTimeout(redirectTimer);
    };
  }, [navigate]);

  return (
    <div className="min-h-screen bg-background flex items-center justify-center relative overflow-hidden">
      {/* Subtle geometric background animations - concentrated around center with concentric circles */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none flex items-center justify-center">
        <div className="relative w-full max-w-4xl h-full">
          {/* Concentric circles - top left */}
          <div className="absolute top-[35%] left-[35%] -translate-x-1/2 -translate-y-1/2">
            <div className="absolute w-20 h-20 border border-primary/6 rounded-full animate-float-smooth" style={{ animationDelay: '0s' }} />
            <div className="absolute w-16 h-16 border border-primary/7 rounded-full animate-float-smooth-reverse" style={{ animationDelay: '0.2s' }} />
            <div className="absolute w-12 h-12 border border-primary/8 rounded-full animate-float-smooth" style={{ animationDelay: '0.4s' }} />
          </div>
          
          {/* Concentric circles - center */}
          <div className="absolute top-[38%] left-[50%] -translate-x-1/2 -translate-y-1/2">
            <div className="absolute w-24 h-24 border border-primary/5 rounded-full animate-float-smooth-reverse" style={{ animationDelay: '0.1s' }} />
            <div className="absolute w-18 h-18 border border-primary/6 rounded-full animate-float-smooth" style={{ animationDelay: '0.3s' }} />
            <div className="absolute w-14 h-14 border border-primary/7 rounded-full animate-float-smooth-reverse" style={{ animationDelay: '0.5s' }} />
            <div className="absolute w-10 h-10 border border-primary/8 rounded-full animate-float-smooth" style={{ animationDelay: '0.7s' }} />
          </div>
          
          {/* Concentric circles - top right */}
          <div className="absolute top-[40%] left-[65%] -translate-x-1/2 -translate-y-1/2">
            <div className="absolute w-18 h-18 border border-primary/6 rounded-full animate-float-smooth" style={{ animationDelay: '0.6s' }} />
            <div className="absolute w-14 h-14 border border-primary/7 rounded-full animate-float-smooth-reverse" style={{ animationDelay: '0.8s' }} />
            <div className="absolute w-10 h-10 border border-primary/8 rounded-full animate-float-smooth" style={{ animationDelay: '1s' }} />
          </div>
          
          {/* Concentric circles - bottom left */}
          <div className="absolute top-[52%] left-[38%] -translate-x-1/2 -translate-y-1/2">
            <div className="absolute w-22 h-22 border border-primary/6 rounded-full animate-float-smooth-reverse" style={{ animationDelay: '0.4s' }} />
            <div className="absolute w-16 h-16 border border-primary/7 rounded-full animate-float-smooth" style={{ animationDelay: '0.6s' }} />
            <div className="absolute w-12 h-12 border border-primary/8 rounded-full animate-float-smooth-reverse" style={{ animationDelay: '0.8s' }} />
          </div>
          
          {/* Concentric circles - bottom center */}
          <div className="absolute top-[55%] left-[50%] -translate-x-1/2 -translate-y-1/2">
            <div className="absolute w-20 h-20 border border-primary/5 rounded-full animate-float-smooth" style={{ animationDelay: '0.5s' }} />
            <div className="absolute w-16 h-16 border border-primary/6 rounded-full animate-float-smooth-reverse" style={{ animationDelay: '0.7s' }} />
            <div className="absolute w-12 h-12 border border-primary/7 rounded-full animate-float-smooth" style={{ animationDelay: '0.9s' }} />
          </div>
          
          {/* Concentric circles - bottom right */}
          <div className="absolute top-[53%] left-[62%] -translate-x-1/2 -translate-y-1/2">
            <div className="absolute w-19 h-19 border border-primary/6 rounded-full animate-float-smooth-reverse" style={{ animationDelay: '0.3s' }} />
            <div className="absolute w-15 h-15 border border-primary/7 rounded-full animate-float-smooth" style={{ animationDelay: '0.5s' }} />
            <div className="absolute w-11 h-11 border border-primary/8 rounded-full animate-float-smooth-reverse" style={{ animationDelay: '0.7s' }} />
          </div>
          
          {/* Geometric shapes around center */}
          <div className="absolute top-[33%] left-[42%] w-14 h-14 border border-primary/6 rotate-45 animate-float-smooth" style={{ animationDelay: '0.2s' }} />
          <div className="absolute top-[45%] left-[45%] w-12 h-12 border border-primary/7 rounded-sm rotate-12 animate-float-smooth-reverse" style={{ animationDelay: '1.1s' }} />
          <div className="absolute top-[50%] left-[58%] w-13 h-13 border border-primary/6 rotate-45 animate-float-smooth" style={{ animationDelay: '0.7s' }} />
          
          {/* Upper center shapes */}
          <div className="absolute top-[28%] left-[48%] w-16 h-16 border border-primary/5 rounded-full animate-float-smooth-reverse" style={{ animationDelay: '0.6s' }} />
          <div className="absolute top-[30%] left-[55%] w-12 h-12 border border-primary/7 rotate-30 animate-float-smooth" style={{ animationDelay: '1.3s' }} />
          
          {/* Lower center shapes */}
          <div className="absolute top-[60%] left-[42%] w-15 h-15 border border-primary/6 rounded-lg rotate-15 animate-float-smooth-reverse" style={{ animationDelay: '0.9s' }} />
          <div className="absolute top-[62%] left-[52%] w-17 h-17 border border-primary/5 rounded-full animate-float-smooth" style={{ animationDelay: '0.1s' }} />
          <div className="absolute top-[64%] left-[60%] w-13 h-13 border border-primary/7 rotate-45 animate-float-smooth-reverse" style={{ animationDelay: '1.4s' }} />
        </div>
      </div>

      <div className="text-center px-4 relative z-10">
        {/* Fixed height container to prevent shifting */}
        <div className="h-[500px] flex flex-col items-center justify-center">
          {/* Brand name with animation */}
          <div className="mb-8">
            <h1 className="text-8xl md:text-9xl font-bold tracking-tight">
              <span className="inline-block brand-container">
                {['g', 'l', 'a', 'z', 'e'].map((letter, index) => {
                  // Different directions for each letter
                  const directions = ['left', 'top', 'right', 'bottom', 'diagonal'];
                  return (
                    <span
                      key={index}
                      className={cn(
                        "inline-block brand-letter",
                        `brand-letter-${directions[index]}`,
                        animationComplete && "animation-complete"
                      )}
                      style={{
                        animationDelay: `${index * 0.12 + 0.1}s`,
                      }}
                    >
                      {letter}
                    </span>
                  );
                })}
              </span>
            </h1>
          </div>

          {/* Tagline - fixed position */}
          <div className="h-12 flex items-center justify-center">
            <p className="text-xl md:text-2xl text-muted-foreground font-light tagline-fade-in">
              Securely chat with your personal Data
            </p>
          </div>

          {/* Loader - fixed position, appears after animation completes */}
          <div className="h-12 flex items-center justify-center">
            {showLoader && (
              <div className="loader-fade-in">
                <Loader2 className="w-6 h-6 text-primary animate-spin" />
              </div>
            )}
          </div>
        </div>
      </div>

      <style>{`
        @keyframes float-smooth {
          0% {
            transform: translate(0, 0) rotate(0deg) scale(1);
            opacity: 0.4;
          }
          25% {
            transform: translate(15px, -20px) rotate(5deg) scale(1.1);
            opacity: 0.6;
          }
          50% {
            transform: translate(-10px, -35px) rotate(-5deg) scale(1.15);
            opacity: 0.5;
          }
          75% {
            transform: translate(-20px, -15px) rotate(3deg) scale(1.05);
            opacity: 0.55;
          }
          100% {
            transform: translate(0, 0) rotate(0deg) scale(1);
            opacity: 0.4;
          }
        }

        @keyframes float-smooth-reverse {
          0% {
            transform: translate(0, 0) rotate(0deg) scale(1);
            opacity: 0.4;
          }
          25% {
            transform: translate(-15px, 20px) rotate(-5deg) scale(1.1);
            opacity: 0.6;
          }
          50% {
            transform: translate(10px, 35px) rotate(5deg) scale(1.15);
            opacity: 0.5;
          }
          75% {
            transform: translate(20px, 15px) rotate(-3deg) scale(1.05);
            opacity: 0.55;
          }
          100% {
            transform: translate(0, 0) rotate(0deg) scale(1);
            opacity: 0.4;
          }
        }

        .animate-float-smooth {
          animation: float-smooth 12s cubic-bezier(0.4, 0, 0.6, 1) infinite;
        }

        .animate-float-smooth-reverse {
          animation: float-smooth-reverse 14s cubic-bezier(0.4, 0, 0.6, 1) infinite;
        }

        .brand-container {
          display: inline-block;
        }

        .brand-letter {
          display: inline-block;
          color: hsl(var(--primary));
          opacity: 0;
          will-change: transform, opacity;
          backface-visibility: hidden;
          perspective: 1000px;
        }

        /* g - comes from left */
        .brand-letter-left {
          transform: translate3d(-200px, 0, 0) scale(0.3) rotate(-15deg);
          animation: brandRevealLeft 0.8s cubic-bezier(0.16, 1, 0.3, 1) forwards;
        }

        /* l - comes from top */
        .brand-letter-top {
          transform: translate3d(0, -200px, 0) scale(0.3) rotate(15deg);
          animation: brandRevealTop 0.8s cubic-bezier(0.16, 1, 0.3, 1) forwards;
        }

        /* a - comes from right */
        .brand-letter-right {
          transform: translate3d(200px, 0, 0) scale(0.3) rotate(-15deg);
          animation: brandRevealRight 0.8s cubic-bezier(0.16, 1, 0.3, 1) forwards;
        }

        /* z - comes from bottom */
        .brand-letter-bottom {
          transform: translate3d(0, 200px, 0) scale(0.3) rotate(15deg);
          animation: brandRevealBottom 0.8s cubic-bezier(0.16, 1, 0.3, 1) forwards;
        }

        /* e - comes from diagonal (bottom-right) */
        .brand-letter-diagonal {
          transform: translate3d(150px, 150px, 0) scale(0.3) rotate(-20deg);
          animation: brandRevealDiagonal 0.8s cubic-bezier(0.16, 1, 0.3, 1) forwards;
        }

        .brand-letter.animation-complete {
          opacity: 1 !important;
          transform: translate3d(0, 0, 0) scale(1) rotate(0deg) !important;
          will-change: auto;
        }

        @keyframes brandRevealLeft {
          0% {
            opacity: 0;
            transform: translate3d(-200px, 0, 0) scale(0.3) rotate(-15deg);
          }
          60% {
            opacity: 0.95;
            transform: translate3d(8px, -5px, 0) scale(1.08) rotate(2deg);
          }
          100% {
            opacity: 1;
            transform: translate3d(0, 0, 0) scale(1) rotate(0deg);
          }
        }

        @keyframes brandRevealTop {
          0% {
            opacity: 0;
            transform: translate3d(0, -200px, 0) scale(0.3) rotate(15deg);
          }
          60% {
            opacity: 0.95;
            transform: translate3d(-3px, 8px, 0) scale(1.08) rotate(-2deg);
          }
          100% {
            opacity: 1;
            transform: translate3d(0, 0, 0) scale(1) rotate(0deg);
          }
        }

        @keyframes brandRevealRight {
          0% {
            opacity: 0;
            transform: translate3d(200px, 0, 0) scale(0.3) rotate(-15deg);
          }
          60% {
            opacity: 0.95;
            transform: translate3d(-8px, -5px, 0) scale(1.08) rotate(2deg);
          }
          100% {
            opacity: 1;
            transform: translate3d(0, 0, 0) scale(1) rotate(0deg);
          }
        }

        @keyframes brandRevealBottom {
          0% {
            opacity: 0;
            transform: translate3d(0, 200px, 0) scale(0.3) rotate(15deg);
          }
          60% {
            opacity: 0.95;
            transform: translate3d(3px, -8px, 0) scale(1.08) rotate(-2deg);
          }
          100% {
            opacity: 1;
            transform: translate3d(0, 0, 0) scale(1) rotate(0deg);
          }
        }

        @keyframes brandRevealDiagonal {
          0% {
            opacity: 0;
            transform: translate3d(150px, 150px, 0) scale(0.3) rotate(-20deg);
          }
          60% {
            opacity: 0.95;
            transform: translate3d(-5px, -5px, 0) scale(1.08) rotate(3deg);
          }
          100% {
            opacity: 1;
            transform: translate3d(0, 0, 0) scale(1) rotate(0deg);
          }
        }

        .tagline-fade-in {
          opacity: 0;
          transform: translateY(10px);
          animation: taglineFadeIn 0.6s ease-out forwards;
          animation-delay: 1.2s;
        }

        @keyframes taglineFadeIn {
          from {
            opacity: 0;
            transform: translateY(10px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }

        .loader-fade-in {
          opacity: 0;
          animation: loaderFadeIn 0.3s ease-out forwards;
        }

        @keyframes loaderFadeIn {
          from {
            opacity: 0;
          }
          to {
            opacity: 1;
          }
        }
      `}</style>
    </div>
  );
};

export default Landing;

